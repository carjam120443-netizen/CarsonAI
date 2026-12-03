"""CarsonAI local HTTP server.

Serves the web client and exposes a small API that forwards chat requests to
an Ollama instance on the same machine. The default bind address is loopback.
"""
from __future__ import annotations

import json
import os
import re
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OLLAMA_URL = os.environ.get("CARSONAI_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
HOST = os.environ.get("CARSONAI_HOST", "127.0.0.1")
PORT = int(os.environ.get("CARSONAI_PORT", "8000"))
MAX_BODY_BYTES = 1_000_000
MAX_MESSAGES = 50
MAX_MESSAGE_CHARS = 20_000
MODEL_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,119}$")

# The GitHub Pages frontend is trusted to call this loopback-only backend.
# Additional exact origins can be supplied as a comma-separated environment
# variable. Do not use "*" here: the API is intentionally origin-restricted.
ALLOWED_ORIGINS = {
    f"http://localhost:{PORT}",
    f"http://127.0.0.1:{PORT}",
    "https://carjam120443-netizen.github.io",
}
extra_origins = os.environ.get("CARSONAI_ALLOWED_ORIGIN", "")
ALLOWED_ORIGINS.update(
    origin.strip().rstrip("/")
    for origin in extra_origins.split(",")
    if origin.strip()
)


def validate_chat_payload(payload: object) -> tuple[str, list[dict[str, str]]]:
    """Validate and normalize an incoming chat payload."""
    if not isinstance(payload, dict):
        raise ValueError("The request body must be a JSON object.")

    model = payload.get("model")
    if not isinstance(model, str) or not MODEL_PATTERN.fullmatch(model.strip()):
        raise ValueError("A valid model name is required.")

    messages = payload.get("messages")
    if not isinstance(messages, list) or not 1 <= len(messages) <= MAX_MESSAGES:
        raise ValueError(f"Send between 1 and {MAX_MESSAGES} chat messages.")

    clean_messages: list[dict[str, str]] = []
    for item in messages:
        if not isinstance(item, dict) or item.get("role") not in {"system", "user", "assistant"}:
            raise ValueError("Each message must have a supported role.")
        content = item.get("content")
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Message content must be non-empty text.")
        if len(content) > MAX_MESSAGE_CHARS:
            raise ValueError(f"Each message must be under {MAX_MESSAGE_CHARS:,} characters.")
        clean_messages.append({"role": item["role"], "content": content})

    return model.strip(), clean_messages


def ollama_get(path: str) -> dict:
    request = Request(OLLAMA_URL + path, headers={"Accept": "application/json"})
    with urlopen(request, timeout=8) as response:
        data = json.loads(response.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Ollama returned an invalid response.")
    return data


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

    def api_origin_allowed(self) -> bool:
        origin = self.headers.get("Origin")
        return not origin or origin.rstrip("/") in ALLOWED_ORIGINS

    def do_OPTIONS(self) -> None:
        origin = self.headers.get("Origin", "").rstrip("/")
        if origin not in ALLOWED_ORIGINS:
            self.send_json(403, {"error": "This website origin is not allowed."})
            return
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Max-Age", "600")
        self.end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path.startswith("/api/") and not self.api_origin_allowed():
            self.send_json(403, {"error": "This website origin is not allowed."})
            return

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
                models = [
                    item.get("name", "")
                    for item in data.get("models", [])
                    if isinstance(item, dict) and item.get("name")
                ]
                self.send_json(200, {"models": models})
            except (OSError, URLError, TimeoutError, ValueError) as exc:
                self.send_json(503, {"error": "Could not list Ollama models: " + str(exc)})
            return

        if path.startswith("/api/"):
            self.send_json(404, {"error": "Unknown API endpoint."})
            return
        super().do_GET()

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/chat":
            self.send_json(404, {"error": "Unknown API endpoint."})
            return
        if not self.api_origin_allowed():
            self.send_json(403, {"error": "This website origin is not allowed."})
            return
        if "application/json" not in self.headers.get("Content-Type", "").lower():
            self.send_json(415, {"error": "Send the request as application/json."})
            return

        try:
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self.send_json(400, {"error": "Invalid Content-Length header."})
                return
            if length < 2:
                self.send_json(400, {"error": "The request body is empty."})
                return
            if length > MAX_BODY_BYTES:
                self.send_json(413, {"error": "Request body exceeds the 1 MB limit."})
                return

            raw_body = self.rfile.read(length)
            if len(raw_body) != length:
                self.send_json(400, {"error": "Request body was incomplete."})
                return
            payload = json.loads(raw_body.decode("utf-8"))
            model, messages = validate_chat_payload(payload)

            # Refuse unknown model names instead of silently triggering a pull.
            installed = ollama_get("/api/tags").get("models", [])
            installed_names = {
                item.get("name") for item in installed if isinstance(item, dict)
            }
            if model not in installed_names:
                self.send_json(400, {
                    "error": f"Model '{model}' is not installed. Check the name with /api/models."
                })
                return

            body = json.dumps({
                "model": model,
                "messages": messages,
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
            reply = result.get("message", {}).get("content") if isinstance(result, dict) else None
            if not isinstance(reply, str) or not reply.strip():
                self.send_json(502, {"error": "Ollama returned an empty or unexpected response."})
                return
            self.send_json(200, {"reply": reply, "model": result.get("model", model)})

        except HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            self.send_json(502, {"error": "Ollama rejected the request: " + (detail or str(exc))})
        except (OSError, URLError, TimeoutError) as exc:
            self.send_json(503, {"error": "Cannot reach Ollama at " + OLLAMA_URL + ": " + str(exc)})
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.send_json(400, {"error": "Invalid JSON request: " + str(exc)})
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})


class CarsonHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    print(f"CarsonAI server: http://{HOST}:{PORT}")
    print(f"Ollama endpoint: {OLLAMA_URL}")
    print("Binding to loopback by default; do not expose this unauthenticated server publicly.")
    print("Press Ctrl+C to stop.")
    CarsonHTTPServer((HOST, PORT), CarsonHandler).serve_forever()
