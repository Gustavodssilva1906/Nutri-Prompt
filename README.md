# NutriPrompt

Gerador de planos alimentares com IA para nutricionistas.

Back-end em Python (FastAPI e SQLAlchemy) e front-end em React com TypeScript.

## Funcionalidades

- Cadastro e login com e-mail e senha.
- Cadastro e listagem de pacientes.
- Geração de dieta de 7 dias com calorias, macronutrientes e justificativa.
- Histórico de dietas, visível só para quem as criou.

## Como rodar

Requer Python 3.12 e Node.js 22.

```bash
cp .env.example .env            # Windows: copy .env.example .env
# preencha JWT_SECRET e as variáveis LLM_*

cd frontend
npm ci
npm run build

cd ../backend
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:create_app --factory
```

Abra http://localhost:8000.

Com SQLite, o banco é o arquivo `backend/nutriprompt.db`. As tabelas são criadas na primeira execução. Mudanças futuras no esquema precisarão de uma ferramenta de migração, como o Alembic.

Para desenvolver o front-end, deixe o back-end rodando e execute `npm run dev` em `frontend`.

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
python -m pytest                # API
playwright install chromium
python -m tests.e2e             # navegador (compile o front-end antes)
```

Os testes usam uma IA simulada. Para usar MySQL, defina `TEST_DATABASE_URL` apontando para um banco **descartável**, pois as tabelas são apagadas.

## Antes de usar em produção

Sirva por HTTPS, defina `COOKIE_SECURE=true` e adicione um limite de tentativas de login. Ainda não há recuperação de senha.

## Privacidade (LGPD)

Idade, sexo, medidas, objetivo, restrições, patologias e preferências do paciente são enviados a um serviço externo de IA. O nome não é enviado; evite dados de identificação nos campos de texto livre. Obtenha o consentimento do paciente e revise cada plano antes de usá-lo.

## Licença

MIT.
