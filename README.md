# CarsonAI

**Your personal AI chat workspace.**

CarsonAI is a web chat interface with a local Python backend. The backend connects to [Ollama](https://ollama.com/) so you can run an open model on your own computer. CarsonAI does not train a model yet; it provides the chat application and inference connection that a future CarsonLLM project can build on.

## Backend capabilities

- `GET /api/health` — checks whether Ollama responds and reports its version
- `GET /api/models` — lists models already installed in Ollama
- `POST /api/chat` — validates a conversation and requests one non-streaming response
- Request size, message count, role, content, and model-name validation
- Localhost-only binding by default and a restrictive CORS origin allowlist
- Python standard library only; no third-party backend packages

## Run locally

1. Install [Python 3.10 or newer](https://www.python.org/downloads/) and [Ollama](https://ollama.com/download).
2. Start Ollama and download a model. For example:

   ```powershell
   ollama pull qwen2.5:3b
   ```

3. From the CarsonAI repository directory, start the backend:

   ```powershell
   py backend/server.py
   ```

4. Open **http://127.0.0.1:8000**. The interface is served by the backend, so same-origin API requests work without extra CORS configuration.
5. Open Settings, turn off **Demo mode**, and use the exact model name shown by `ollama list`.

### Configuration

The defaults are suitable for a local development machine:

| Variable | Default | Purpose |
|---|---|---|
| `CARSONAI_HOST` | `127.0.0.1` | Bind address; keep this on loopback for local use |
| `CARSONAI_PORT` | `8000` | Web/API server port |
| `CARSONAI_OLLAMA_URL` | `http://127.0.0.1:11434` | Ollama API address |
| `CARSONAI_ALLOWED_ORIGIN` | unset | One additional trusted browser origin for deliberate cross-origin setups |

Do not set the bind address to `0.0.0.0` or expose this server to the internet. The backend currently has no user authentication or rate limiting. The optional extra origin should only be used when you control that frontend and understand that it can send prompts to your local model.

## API examples

Check the backend:

```http
GET /api/health
```

List installed models:

```http
GET /api/models
```

Send a chat:

```http
POST /api/chat
Content-Type: application/json

{
  "model": "qwen2.5:3b",
  "messages": [
    { "role": "user", "content": "Hello, CarsonAI." }
  ]
}
```

Successful chat response:

```json
{
  "reply": "Hello! How can I help?",
  "model": "qwen2.5:3b"
}
```

## Tests

Run backend validation tests from the repository root:

```powershell
py -m unittest discover -s backend -p "test_*.py"
```

## GitHub Pages

The workflow in `.github/workflows/pages.yml` publishes the static interface. GitHub Pages cannot run the Python backend or host an Ollama model. The published site stays in Demo mode unless a separately hosted backend is configured. The default backend intentionally does not allow the public GitHub Pages origin; this avoids silently making a local model available to every visitor of a public page.

For the first deployment, open **Settings → Pages** and set the build and deployment source to **GitHub Actions**.

## Project layout

```text
CarsonAI/
├── .github/workflows/pages.yml
├── backend/
│   ├── server.py
│   └── test_server.py
├── app.js
├── index.html
├── styles.css
└── README.md
```

## Roadmap

- [x] First chat interface
- [x] Demo mode
- [x] Local Ollama backend
- [x] GitHub Pages deployment workflow
- [x] Backend input validation and model discovery endpoint
- [ ] Model picker populated from the backend
- [ ] Multiple named conversations
- [ ] CarsonAI system personality and configurable instructions
- [ ] Optional streaming responses
- [ ] Explore an independently trained or fine-tuned CarsonLLM

## Privacy

In local mode, chat requests go to the backend URL configured in Settings. With the default setup, that is your own computer and Ollama. Chat history and settings are stored in your browser's local storage. Demo mode does not send chat messages to a model.

CarsonAI is an independent project. Model licenses and usage terms depend on whichever model you choose to download.
