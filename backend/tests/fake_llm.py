"""Simula um serviço compatível com /chat/completions, só para testes."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PLAN = "| Dia | Refeição | Alimento | Quantidade |\n|---|---|---|---|\n| 1 | Café da Manhã | Ovos mexidos | 2 un |"
VALID = {
    "diet_plan": PLAN, "justification": "Atende à meta calculada.", "daily_calories": 1850,
    "protein_percent": 30, "carbs_percent": 45, "fats_percent": 25,
}


class FakeLLM:
    def __init__(self):
        self.status, self.content, self.requests = 200, json.dumps(VALID), []
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                fake.requests.append({"path": self.path, "auth": self.headers["Authorization"], "body": json.loads(body)})
                reply = json.dumps({"choices": [{"message": {"content": fake.content}}]}).encode()
                self.send_response(fake.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(reply)))
                self.end_headers()
                self.wfile.write(reply)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()
