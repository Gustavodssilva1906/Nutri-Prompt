import json
import os
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.models import Base
from app.security import COOKIE

from .fake_llm import VALID, FakeLLM

SECRET = "segredo-de-teste-com-mais-de-32-caracteres"
PATIENT = {
    "name": "Maria Sigilosa", "age": 35, "sex": "Feminino", "weight": 70.5, "height": 165,
    "activity_level": "Leve", "objective": "Emagrecimento", "restrictions": "lactose",
}


@pytest.fixture
def fake():
    server = FakeLLM()
    yield server
    server.close()


@pytest.fixture
def make_app(tmp_path, fake):
    apps = []

    def make(**overrides):
        values = dict(
            database_url=os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp_path}/t.db"),
            jwt_secret=SECRET, llm_api_url=fake.url, llm_api_key="chave", llm_model="modelo",
            frontend_dist=tmp_path / "dist",
        )
        app = create_app(Settings(_env_file=None, **{**values, **overrides}))
        apps.append(app)
        return app

    yield make
    for app in apps:
        Base.metadata.drop_all(app.state.engine)
        app.state.engine.dispose()


@pytest.fixture
def app(make_app):
    return make_app()


def signed_in(app, email="ana@exemplo.com"):
    client = TestClient(app)
    reply = client.post("/api/auth/register", json={"name": "Ana", "email": email, "password": "senha-forte"})
    assert reply.status_code == 201, reply.text
    return client


def add_patient(client, **changes):
    reply = client.post("/api/patients", json={**PATIENT, **changes})
    assert reply.status_code == 201, reply.text
    return reply.json()["id"]


def test_register_login_logout(app):
    client = signed_in(app)
    assert client.get("/api/auth/me").json()["email"] == "ana@exemplo.com"
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    wrong = client.post("/api/auth/login", json={"email": "ana@exemplo.com", "password": "errada-123"})
    assert wrong.status_code == 401
    ok = client.post("/api/auth/login", json={"email": "ANA@exemplo.com", "password": "senha-forte"})
    assert ok.status_code == 200
    assert "HttpOnly" in ok.headers["set-cookie"] and "SameSite=lax" in ok.headers["set-cookie"]
    assert "password" not in ok.text


def test_duplicate_email_and_weak_password(app):
    client = signed_in(app)
    body = {"name": "Outra", "email": "ana@exemplo.com", "password": "senha-forte"}
    assert client.post("/api/auth/register", json=body).status_code == 409
    weak = client.post("/api/auth/register", json={**body, "email": "b@exemplo.com", "password": "123"})
    assert weak.status_code == 422 and "senha" in weak.json()["detail"]


@pytest.mark.parametrize("secret,days", [("x" * 40, 1), (SECRET, -1)])
def test_forged_or_expired_session(app, secret, days):
    client = signed_in(app)
    user_id = client.get("/api/auth/me").json()["id"]
    token = jwt.encode({"sub": user_id, "exp": datetime.now(timezone.utc) + timedelta(days=days)}, secret)
    client.cookies.clear()
    client.cookies.set(COOKIE, token)
    assert client.get("/api/patients").status_code == 401


@pytest.mark.parametrize("method,url", [
    ("get", "/api/patients"), ("post", "/api/patients"), ("get", "/api/patients/x"),
    ("get", "/api/patients/x/diets"), ("post", "/api/patients/x/diets"), ("get", "/api/diets"),
])
def test_requires_login(app, method, url):
    assert getattr(TestClient(app), method)(url, **({"json": PATIENT} if method == "post" else {})).status_code == 401


def test_create_and_read_patient(app):
    client = signed_in(app)
    patient_id = add_patient(client)
    assert client.get(f"/api/patients/{patient_id}").json()["weight"] == 70.5
    assert [p["id"] for p in client.get("/api/patients").json()] == [patient_id]


@pytest.mark.parametrize("field,value", [
    ("name", "  "), ("age", 0), ("age", "abc"), ("weight", 900), ("height", 5), ("objective", "Outro"),
])
def test_rejects_invalid_patient(app, field, value):
    client = signed_in(app)
    assert client.post("/api/patients", json={**PATIENT, field: value}).status_code == 422
    assert client.get("/api/patients").json() == []


def test_generate_and_list_diet(app, fake):
    client = signed_in(app)
    patient_id = add_patient(client)
    reply = client.post(f"/api/patients/{patient_id}/diets")
    assert reply.status_code == 201, reply.text
    assert reply.json()["daily_calories"] == 1850
    assert client.get("/api/diets").json() == [reply.json()]
    assert client.get(f"/api/patients/{patient_id}/diets").json() == [reply.json()]
    sent = fake.requests[0]
    assert sent["path"] == "/v1/chat/completions" and sent["auth"] == "Bearer chave"
    text = json.dumps(sent["body"], ensure_ascii=False)
    assert "lactose" in text and "70.5 kg" in text and "Maria Sigilosa" not in text


def test_other_user_sees_nothing(app, fake):
    ana = signed_in(app)
    patient_id = add_patient(ana)
    ana.post(f"/api/patients/{patient_id}/diets")
    bia = signed_in(app, "bia@exemplo.com")
    assert bia.get("/api/patients").json() == [] and bia.get("/api/diets").json() == []
    assert bia.get(f"/api/patients/{patient_id}").status_code == 404
    assert bia.get(f"/api/patients/{patient_id}/diets").status_code == 404
    assert bia.post(f"/api/patients/{patient_id}/diets").status_code == 404
    assert len(fake.requests) == 1


@pytest.mark.parametrize("status,content", [
    (500, "{}"), (200, "texto solto"), (200, None), (200, json.dumps({**VALID, "fats_percent": 90})),
])
def test_bad_llm_reply_saves_nothing(app, fake, status, content):
    client = signed_in(app)
    patient_id = add_patient(client)
    fake.status, fake.content = status, content
    assert client.post(f"/api/patients/{patient_id}/diets").status_code == 502
    assert client.get("/api/diets").json() == []


def test_llm_not_configured(make_app):
    client = signed_in(make_app(llm_api_key=""))
    assert client.post(f"/api/patients/{add_patient(client)}/diets").status_code == 412


def test_secret_is_required():
    with pytest.raises(ValueError):
        Settings(_env_file=None, jwt_secret="curto")


def test_static_files_stay_inside_dist(make_app, tmp_path):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.html").write_text("pagina")
    (tmp_path / "segredo.txt").write_text("SEGREDO")
    client = TestClient(make_app())
    assert client.get("/").text == "pagina" and client.get("/qualquer").text == "pagina"
    assert "SEGREDO" not in client.get("/%2e%2e/segredo.txt").text
    assert client.get("/api/nada").status_code == 404
