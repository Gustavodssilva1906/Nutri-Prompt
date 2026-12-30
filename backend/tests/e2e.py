"""Teste no navegador. Compile o front-end antes e rode: python -m tests.e2e"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time

import httpx
from playwright.sync_api import expect, sync_playwright

from .fake_llm import FakeLLM


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main():
    fake, port, tmp = FakeLLM(), free_port(), tempfile.mkdtemp()
    base = f"http://localhost:{port}"
    env = {
        **os.environ,
        "DATABASE_URL": os.getenv("TEST_DATABASE_URL", f"sqlite:///{tmp}/e2e.db"),
        "JWT_SECRET": "segredo-de-teste-com-mais-de-32-caracteres",
        "LLM_API_URL": fake.url, "LLM_API_KEY": "chave", "LLM_MODEL": "modelo",
    }
    server = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:create_app", "--factory", "--port", str(port), "--log-level", "warning"],
        env=env,
    )
    try:
        for _ in range(100):
            try:
                httpx.get(f"{base}/api/health")
                break
            except httpx.HTTPError:
                time.sleep(0.1)
        run(base, fake, tmp)
    finally:
        server.terminate()
        fake.close()


def ok(step):
    print("OK", step, flush=True)


def run(base, fake, tmp):
    email = f"ana{int(time.time())}@exemplo.com"
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROME_PATH"), args=["--no-sandbox"])
        page = browser.new_page()
        crashes = []
        page.on("pageerror", lambda e: crashes.append(str(e)))
        button = lambda name: page.get_by_role("button", name=name, exact=True)

        page.goto(base)
        button("Criar uma conta").click()
        page.get_by_label("Seu nome").fill("Ana")
        page.get_by_label("E-mail").fill(email)
        page.get_by_label("Senha").fill("senha-forte")
        button("Criar conta").click()
        expect(page.get_by_text("Nenhum paciente criado ainda")).to_be_visible()
        ok("criar conta")

        page.get_by_label("Nome do Paciente").fill("Maria Teste")
        page.get_by_label("Idade", exact=True).fill("999")
        page.get_by_label("Peso (kg)").fill("70.5")
        page.get_by_label("Altura (cm)").fill("165")
        button("Criar Paciente").click()
        expect(page.get_by_text("Confira os campos: idade")).to_be_visible()
        ok("validação mostrada na tela")

        page.get_by_label("Idade", exact=True).fill("35")
        for label, option in [("Sexo", "Feminino"), ("Nível de Atividade", "Leve"), ("Objetivo", "Emagrecimento")]:
            page.get_by_label(label).click()
            page.get_by_role("option", name=option).click()
        page.get_by_label("Restrições/Alergias").fill("lactose")
        button("Criar Paciente").click()
        expect(page.get_by_text("35 anos")).to_be_visible()
        expect(page.get_by_label("Nome do Paciente")).to_have_value("")
        ok("cadastrar paciente com peso decimal e listas")

        fake.status = 500
        button("Gerar Dieta").click()
        expect(page.get_by_text("Não foi possível falar com o serviço de IA")).to_be_visible()
        ok("erro da IA mostrado na tela")

        fake.status = 200
        button("Gerar Dieta").click()
        expect(page.get_by_role("cell", name="Ovos mexidos")).to_be_visible()
        expect(page.get_by_text("Dieta - Maria Teste")).to_be_visible()
        expect(page.get_by_text("1850 kcal")).to_be_visible()
        expect(page.get_by_text("Atende à meta calculada.")).to_be_visible()
        assert "Maria Teste" not in json.dumps(fake.requests, ensure_ascii=False)
        page.screenshot(path=f"{tmp}/dieta.png", full_page=True)
        ok("gerar e exibir dieta, sem enviar o nome à IA")

        page.reload()
        page.get_by_role("tab", name="Dietas Geradas").click()
        expect(page.get_by_text("Dieta - Maria Teste")).to_be_visible()
        ok("sessão e dados persistem ao recarregar")

        button("Sair").click()
        page.get_by_label("E-mail").fill(email)
        page.get_by_label("Senha").fill("errada-123")
        button("Entrar").click()
        expect(page.get_by_text("E-mail ou senha incorretos")).to_be_visible()
        page.get_by_label("Senha").fill("senha-forte")
        button("Entrar").click()
        expect(page.get_by_text("Maria Teste").first).to_be_visible()
        ok("sair e entrar de novo")

        other = browser.new_context(viewport={"width": 375, "height": 800}).new_page()
        other.on("pageerror", lambda e: crashes.append(str(e)))
        other.goto(base)
        other.get_by_role("button", name="Criar uma conta").click()
        other.get_by_label("Seu nome").fill("Bia")
        other.get_by_label("E-mail").fill("bia" + email)
        other.get_by_label("Senha").fill("senha-forte")
        other.get_by_role("button", name="Criar conta", exact=True).click()
        expect(other.get_by_text("Nenhum paciente criado ainda")).to_be_visible()
        assert other.evaluate("document.documentElement.scrollWidth <= innerWidth"), "rolagem lateral no celular"
        other.screenshot(path=f"{tmp}/celular.png", full_page=True)
        ok("outra conta não vê os dados; tela de celular")

        page.context.clear_cookies()
        page.get_by_role("button", name="Gerar Dieta").click()
        expect(button("Entrar")).to_be_visible()
        ok("sessão expirada volta ao login")

        assert not crashes, crashes
        browser.close()
    print("capturas em", tmp)


if __name__ == "__main__":
    main()
