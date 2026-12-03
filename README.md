# CarsonAI

**Your personal AI chat workspace.**

CarsonAI starts as a web chat interface with a local backend. The backend connects to [Ollama](https://ollama.com/) so you can run an open model on your own computer. The project does not train a model yet; it provides the chat application and inference connection that a future CarsonLLM project can build on.

## Features

- Responsive chat interface with saved conversation history in your browser
- Demo mode so the interface can be tried without a model
- Local Python backend with no third-party Python packages
- Ollama integration for model replies and connection checks
- Model name and backend URL settings
- GitHub Pages workflow for publishing the static interface

## Run it locally

1. Install [Ollama](https://ollama.com/download) and start it.
2. Download a model using the Ollama app or terminal. For example:

   ```powershell
   ollama pull qwen2.5:3b
   ```

3. Open a terminal in the CarsonAI repository and start the web server:

   ```powershell
   py backend/server.py
   ```

4. Open **http://127.0.0.1:8000** in your browser.
5. Open Settings, turn off **Demo mode**, and set the model name to the exact name shown by `ollama list` (for example, `qwen2.5:3b`).
6. Send a message.

The backend uses Python's standard library. No `pip install` step is needed.

## GitHub Pages

The workflow in `.github/workflows/pages.yml` publishes the static website whenever a commit reaches `main`.

For the first deployment, open the repository's **Settings → Pages** and set the build and deployment source to **GitHub Actions**. The published page can run in Demo mode. GitHub Pages cannot run the Python backend or host an Ollama model; to use a real model from the published site, you must separately host the backend and set its URL in CarsonAI Settings. Do not expose a local Ollama server or an unauthenticated backend directly to the public internet.

## Project layout

```text
CarsonAI/
├── .github/workflows/pages.yml
├── backend/server.py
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
- [ ] Model picker populated from the backend
- [ ] Multiple named conversations
- [ ] CarsonAI system personality and configurable instructions
- [ ] Explore an independently trained or fine-tuned CarsonLLM

## Privacy

In local mode, chat requests are sent to the backend URL configured in Settings. With the default local setup, that is your own computer and Ollama. Chat history and settings are stored in your browser's local storage. Demo mode does not send chat messages to a model.

CarsonAI is an independent project. Model licenses and usage terms depend on whichever model you choose to download.
