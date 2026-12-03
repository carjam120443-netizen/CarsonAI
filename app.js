const STORAGE_KEY = "carsonai.v1";
const DEFAULT_MODEL = "qwen2.5:3b";
const $ = (id) => document.getElementById(id);

const state = {
  messages: [],
  busy: false,
  settings: {
    demo: !["localhost", "127.0.0.1"].includes(location.hostname),
    apiUrl: "",
    model: DEFAULT_MODEL
  }
};

function loadState() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "{}");
    if (Array.isArray(saved.messages)) state.messages = saved.messages.slice(-80);
    if (saved.settings && typeof saved.settings === "object") {
      state.settings = { ...state.settings, ...saved.settings };
    }
  } catch {
    localStorage.removeItem(STORAGE_KEY);
  }
}

function persist() {
  localStorage.setItem(STORAGE_KEY, JSON.stringify({
    messages: state.messages.slice(-80),
    settings: state.settings
  }));
}

function isLocalPage() {
  return ["localhost", "127.0.0.1"].includes(location.hostname);
}

function backendBase() {
  const configured = state.settings.apiUrl.trim().replace(/\/$/, "");
  // GitHub Pages is static hosting. Its blank/same-origin default cannot
  // provide the Python API, so use the local backend as the sensible default.
  return configured || (isLocalPage() ? "" : "http://127.0.0.1:8000");
}

function apiUrl(path) {
  return backendBase() + path;
}

async function readApiResponse(response) {
  const contentType = response.headers.get("content-type") || "";
  if (!contentType.toLowerCase().includes("application/json")) {
    const body = await response.text();
    if (body.trimStart().startsWith("<")) {
      throw new Error("The server returned an HTML page instead of CarsonAI's JSON API. Check the Backend URL; GitHub Pages does not host the Python backend.");
    }
    throw new Error("The server did not return JSON (HTTP " + response.status + "). Check the Backend URL.");
  }
  try {
    return await response.json();
  } catch {
    throw new Error("The backend returned invalid JSON (HTTP " + response.status + ").");
  }
}

function setStatus(label, connected = false) {
  $("connection-label").textContent = label;
  $("sidebar-status").textContent = label;
  $("connection-pill").classList.toggle("connected", connected);
  $("connection-pill").querySelector(".status-dot").style.background = connected ? "var(--green)" : "#d5a85e";
  $("sidebar-dot").style.background = connected ? "var(--green)" : "#d5a85e";
  $("model-label").textContent = state.settings.demo ? "Demo assistant" : state.settings.model;
  $("composer-mode").textContent = state.settings.demo
    ? "Demo mode · replies are simulated"
    : "Local model · processed by your backend";
}

function renderMessages() {
  const list = $("message-list");
  list.replaceChildren();
  $("welcome").hidden = state.messages.length > 0;

  for (const message of state.messages) {
    const row = document.createElement("article");
    row.className = "message " + message.role;
    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = message.role === "user" ? "Y" : "C";
    const content = document.createElement("div");
    content.className = "message-content";
    const role = document.createElement("div");
    role.className = "message-role";
    role.textContent = message.role === "user" ? "You" : "CarsonAI";
    const text = document.createElement("div");
    text.className = "message-text";
    text.textContent = message.content;
    content.append(role, text);
    if (message.role === "assistant") {
      const tools = document.createElement("div");
      tools.className = "message-tools";
      const copy = document.createElement("button");
      copy.className = "copy-button";
      copy.type = "button";
      copy.textContent = "Copy response";
      copy.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(message.content);
          copy.textContent = "Copied";
          setTimeout(() => { copy.textContent = "Copy response"; }, 1400);
        } catch {
          copy.textContent = "Copy unavailable";
        }
      });
      tools.append(copy);
      content.append(tools);
    }
    row.append(avatar, content);
    list.append(row);
  }
  if (state.busy) {
    const typing = document.createElement("div");
    typing.className = "message";
    typing.innerHTML = '<div class="message-avatar">C</div><div class="message-content"><div class="message-role">CarsonAI</div><div class="typing-indicator"><i></i><i></i><i></i></div></div>';
    list.append(typing);
  }
  $("conversation").scrollTop = $("conversation").scrollHeight;
}

function setBusy(value) {
  state.busy = value;
  $("send-button").disabled = value;
  $("message-input").disabled = value;
  renderMessages();
}

function demoReply(prompt) {
  const lower = prompt.toLowerCase();
  if (lower.includes("carsonos")) return "Demo response: We can break the CarsonOS feature into a small design, implementation, and testing plan. Connect a real local model in Settings to get generated answers.";
  if (lower.includes("language model") || lower.includes("llm")) return "Demo response: A language model processes text as tokens and predicts likely next tokens based on patterns learned during training. This is sample text, not a model inference.";
  if (lower.includes("debug") || lower.includes("error")) return "Demo response: Start by capturing the exact error, the command that triggered it, and the smallest reproducible example. Connect a local model for real interactive debugging.";
  return "This is a CarsonAI demo reply. Demo mode doesn't run an AI model yet. Open Settings, turn off Demo mode, and connect the local Python backend to use a model running through Ollama.";
}

async function sendMessage(rawText) {
  const content = rawText.trim();
  if (!content || state.busy) return;
  state.messages.push({ role: "user", content });
  persist();
  $("message-input").value = "";
  resizeInput();
  if (state.settings.demo) {
    setBusy(true);
    await new Promise(resolve => setTimeout(resolve, 500));
    state.messages.push({ role: "assistant", content: demoReply(content) });
    setBusy(false);
    persist();
    return;
  }

  setBusy(true);
  try {
    const response = await fetch(apiUrl("/api/chat"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        model: state.settings.model,
        messages: state.messages.slice(-50)
      })
    });
    const data = await readApiResponse(response);
    if (!response.ok) throw new Error(data.error || "Backend request failed (" + response.status + ").");
    if (typeof data.reply !== "string" || !data.reply.trim()) throw new Error("The backend returned an empty response.");
    state.messages.push({ role: "assistant", content: data.reply });
  } catch (error) {
    state.messages.push({
      role: "assistant",
      content: "I couldn't reach the model backend. " + error.message + "\n\nCheck that Ollama is running, the model is installed, and the backend URL in Settings is correct."
    });
  } finally {
    setBusy(false);
    persist();
  }
}

function resizeInput() {
  const input = $("message-input");
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 180) + "px";
}

function openSettings() {
  $("demo-toggle").checked = state.settings.demo;
  $("api-url").value = state.settings.apiUrl || (isLocalPage() ? "" : "http://127.0.0.1:8000");
  $("model-input").value = state.settings.model;
  $("settings-feedback").textContent = "";
  $("settings-dialog").showModal();
}

async function testConnection() {
  const feedback = $("settings-feedback");
  const base = $("api-url").value.trim().replace(/\/$/, "") || (isLocalPage() ? "" : "http://127.0.0.1:8000");
  feedback.textContent = "Checking backend at " + (base || location.origin) + "…";
  try {
    const response = await fetch(base + "/api/health");
    const data = await readApiResponse(response);
    if (!response.ok || !data.ollama) throw new Error(data.error || "Ollama is not reachable.");
    feedback.textContent = "Connected to Ollama" + (data.version ? " · " + data.version : "") + ".";
  } catch (error) {
    let hint = "";
    if (error instanceof TypeError) {
      hint = " Make sure CarsonAI's local Python backend is running at " +
        (base || location.origin) +
        ". If your browser asks for permission to access a local network device, allow it for this site.";
    }
    feedback.textContent = "Connection failed: " + error.message + hint;
  }
}

function saveSettings() {
  state.settings.demo = $("demo-toggle").checked;
  state.settings.apiUrl = $("api-url").value.trim().replace(/\/$/, "") || (isLocalPage() ? "" : "http://127.0.0.1:8000");
  state.settings.model = $("model-input").value.trim() || DEFAULT_MODEL;
  persist();
  setStatus(state.settings.demo ? "Demo mode" : "Local backend");
  $("settings-dialog").close();
}

$("chat-form").addEventListener("submit", event => {
  event.preventDefault();
  sendMessage($("message-input").value);
});
$("message-input").addEventListener("input", resizeInput);
$("message-input").addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    $("chat-form").requestSubmit();
  }
});
$("new-chat").addEventListener("click", () => {
  state.messages = [];
  persist();
  renderMessages();
  $("message-input").focus();
});
$("open-settings").addEventListener("click", openSettings);
$("open-settings-side").addEventListener("click", openSettings);
$("test-connection").addEventListener("click", testConnection);
$("save-settings").addEventListener("click", saveSettings);
document.querySelectorAll("[data-prompt]").forEach(button => {
  button.addEventListener("click", () => sendMessage(button.dataset.prompt));
});

loadState();
setStatus(state.settings.demo ? "Demo mode" : "Local backend");
renderMessages();
