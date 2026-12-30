from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from . import llm, schemas, security
from .config import Settings
from .models import Base, Diet, Patient, User

LABELS = {
    "name": "nome", "email": "e-mail", "password": "senha (8 a 72 caracteres)",
    "age": "idade (1 a 120)", "weight": "peso (1 a 500 kg)", "height": "altura (30 a 260 cm)",
}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = create_engine(settings.database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    Sessions = sessionmaker(engine, expire_on_commit=False)

    app = FastAPI(title="NutriPrompt")
    app.state.engine = engine

    def get_db():
        with Sessions() as db:
            yield db

    DB = Annotated[Session, Depends(get_db)]

    def current_user(request: Request, db: DB) -> User:
        user_id = security.read_token(request.cookies.get(security.COOKIE, ""), settings.jwt_secret)
        user = db.get(User, user_id) if user_id else None
        if not user:
            raise HTTPException(401, "Faça login para continuar.")
        return user

    Me = Annotated[User, Depends(current_user)]

    def owned_patient(db: Session, patient_id: str, user: User) -> Patient:
        patient = db.get(Patient, patient_id)
        if not patient or patient.user_id != user.id:
            raise HTTPException(404, "Paciente não encontrado.")
        return patient

    def start_session(response: Response, user: User):
        response.set_cookie(
            security.COOKIE,
            security.create_token(user.id, settings.jwt_secret, settings.session_days),
            max_age=settings.session_days * 86400,
            httponly=True,
            samesite="lax",
            secure=settings.cookie_secure,
        )

    @app.exception_handler(RequestValidationError)
    def invalid_input(_, error: RequestValidationError):
        fields = {str(e["loc"][-1]) for e in error.errors()}
        names = ", ".join(sorted(LABELS.get(f, f) for f in fields))
        return JSONResponse({"detail": f"Confira os campos: {names}."}, status_code=422)

    @app.exception_handler(SQLAlchemyError)
    def database_error(_, __):
        return JSONResponse({"detail": "Banco de dados indisponível. Tente novamente."}, status_code=503)

    @app.get("/api/health")
    def health():
        return {"ok": True}

    @app.post("/api/auth/register", response_model=schemas.UserOut, status_code=201)
    def register(data: schemas.Register, response: Response, db: DB):
        user = User(name=data.name, email=data.email.lower(), password_hash=security.hash_password(data.password))
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            raise HTTPException(409, "Este e-mail já está cadastrado.")
        start_session(response, user)
        return user

    @app.post("/api/auth/login", response_model=schemas.UserOut)
    def login(data: schemas.Login, response: Response, db: DB):
        user = db.scalar(select(User).where(User.email == data.email.lower()))
        if not user or not security.check_password(data.password, user.password_hash):
            raise HTTPException(401, "E-mail ou senha incorretos.")
        start_session(response, user)
        return user

    @app.post("/api/auth/logout", status_code=204)
    def logout(response: Response):
        response.delete_cookie(security.COOKIE)

    @app.get("/api/auth/me", response_model=schemas.UserOut)
    def me(user: Me):
        return user

    @app.post("/api/patients", response_model=schemas.PatientOut, status_code=201)
    def create_patient(data: schemas.PatientIn, user: Me, db: DB):
        patient = Patient(user_id=user.id, **data.model_dump())
        db.add(patient)
        db.commit()
        return patient

    @app.get("/api/patients", response_model=list[schemas.PatientOut])
    def list_patients(user: Me, db: DB):
        query = select(Patient).where(Patient.user_id == user.id).order_by(Patient.created_at.desc())
        return db.scalars(query).all()

    @app.get("/api/patients/{patient_id}", response_model=schemas.PatientOut)
    def get_patient(patient_id: str, user: Me, db: DB):
        return owned_patient(db, patient_id, user)

    @app.post("/api/patients/{patient_id}/diets", response_model=schemas.DietOut, status_code=201)
    def create_diet(patient_id: str, user: Me, db: DB):
        patient = owned_patient(db, patient_id, user)
        if not settings.llm_configured:
            raise HTTPException(412, "A API de IA não está configurada. A dieta não foi gerada.")
        user_id = user.id
        db.commit()  # libera a conexão enquanto a IA responde
        try:
            result = llm.generate_diet(settings, patient)
        except llm.LLMError as error:
            raise HTTPException(502, str(error))
        diet = Diet(user_id=user_id, patient_id=patient_id, **result.model_dump())
        db.add(diet)
        db.commit()
        return diet

    def diets_where(db: Session, condition):
        return db.scalars(select(Diet).where(condition).order_by(Diet.created_at.desc())).all()

    @app.get("/api/patients/{patient_id}/diets", response_model=list[schemas.DietOut])
    def list_patient_diets(patient_id: str, user: Me, db: DB):
        owned_patient(db, patient_id, user)
        return diets_where(db, Diet.patient_id == patient_id)

    @app.get("/api/diets", response_model=list[schemas.DietOut])
    def list_diets(user: Me, db: DB):
        return diets_where(db, Diet.user_id == user.id)

    # Em produção, o mesmo servidor entrega o front-end compilado
    dist = settings.frontend_dist.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Rota não encontrada.")
        file = (dist / path).resolve()
        if file.is_file() and file.is_relative_to(dist):
            return FileResponse(file)
        if (dist / "index.html").is_file():
            return FileResponse(dist / "index.html")
        raise HTTPException(404, "Front-end não compilado. Rode npm run build na pasta frontend.")

    return app
