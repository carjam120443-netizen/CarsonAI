"""CarsonAI local web/API server.

Serves the static interface and proxies chat requests to a local Ollama instance.
The server binds to loopback by default so it is not exposed to the local network.
"""
from __future__ import annotations

import json
import mimetypes
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OLLAMA_URL = os.environ.get("CARSONAI_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
HOST = os.environ.get("CARSONAI_HOST", "127.0.0.1")
PORT = int(os.environ.get("CARSONAI_PORT", "8000"))
ALLOWED_ORIGINS = {
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://carjam120443-netizen.github.io",
}
extra_origin = os.environ.get("CARSONAI_ALLOWED_ORIGIN")
if extra_origin:
    ALLOWED_ORIGINS.add(extra_origin.rstrip("/"))


def ollama_get(path: str) -> dict:
    request = Request(OLLAMA_URL + path, headers={"Accept": "application/json"})
    with urlopen(request, timeout=8) as response:
        return json.loads(response.read().decode("utf-8"))


class CarsonHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        origin = self.headers.get("Origin", "").rstrip("/")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        origin = self.headers.get("Origin", "").rstrip("/")
        if origin not in ALLOWED_ORIGINS:
            self.send_json(403, {"error": "Origin is not allowed."})
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/health":
            try:
                version = ollama_get("/api/version").get("version", "")
                self.send_json(200, {"ok": True, "ollama": True, "version": version})
            except (OSError, URLError, TimeoutError, ValueError) as exc:
                self.send_json(503, {"ok": False, "ollama": False, "error": str(exc)})
            return
        if path == "/api/models":
            try:
                data = ollama_get("/api/tags")
                models = [item.get("name", "") for item in data.get("models", []) if item.get("name")]
                self.send_json(200, {"models": models})
            except (OSError, URLError, TimeoutError, ValueError) as exc:
                self.send_json(503, {"error": "Could not list Ollama models: " + str(exc)})
            return
        super().do_GET()

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/chat":
            self.send_json(404, {"error": "Unknown API endpoint."})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 2 or length > 1_000_000:
                self.send_json(413, {"error": "Request must be between 2 bytes and 1 MB."})
                return
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            model = payload.get("model", "").strip()
            messages = payload.get("messages")
            if not model or len(model) > 120:
                self.send_json(400, {"error": "A valid model name is required."})
                return
            if not isinstance(messages, list) or not messages or len(messages) > 50:
                self.send_json(400, {"error": "Send between 1 and 50 chat messages."})
                return
            clean_messages = []
            for item in messages:
                if not isinstance(item, dict) or item.get("role") not in {"system", "user", "assistant"}:
                    self.send_json(400, {"error": "Each message must have a supported role and text content."})
                    return
                content = item.get("content")
                if not isinstance(content, str) or len(content) > 20000:
                    self.send_json(400, {"error": "Message content must be text under 20,000 characters."})
                    return
                clean_messages.append({"role": item["role"], "content": content})

            body = json.dumps({
                "model": model,
                "messages": clean_messages,
                "stream": False,
            }).encode("utf-8")
            request = Request(
                OLLAMA_URL + "/api/chat",
                data=body,
                headers={"Content-Type": "application/json", "Accept": "application/json"},
                method="POST",
            )
            with urlopen(request, timeout=300) as response:
                result = json.loads(response.read().decode("utf-8"))
            reply = result.get("message", {}).get("content")
            if not isinstance(reply, str):
                self.send_json(502, {"error": "Ollama returned an unexpected response."})
                return
            self.send_json(200, {"reply": reply, "model": result.get("model", model)})
        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1000]
            self.send_json(502, {"error": "Ollama error: " + (detail or str(exc))})
        except (OSError, URLError, TimeoutError) as exc:
            self.send_json(503, {"error": "Cannot reach Ollama at " + OLLAMA_URL + ": " + str(exc)})
        except (UnicodeDecodeError, json.JSONDecodeError, AttributeError, TypeError) as exc:
            self.send_json(400, {"error": "Invalid request: " + str(exc)})


if __name__ == "__main__":
    print(f"CarsonAI running at http://{HOST}:{PORT}")
    print(f"Ollama endpoint: {OLLAMA_URL}")
    print("Press Ctrl+C to stop.")
    ThreadingHTTPServer((HOST, PORT), CarsonHandler).serve_forever()
