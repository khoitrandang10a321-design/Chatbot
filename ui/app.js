"use strict";

const $ = (id) => document.getElementById(id);
const storageKey = "luat-thuong-mai-chat-v1";
const state = { chats: [], active: null };
const pending = new Map();
const question = $("question");
const mobile = window.matchMedia("(max-width: 47rem)");

function restore() {
  try {
    const stored = JSON.parse(localStorage.getItem(storageKey));
    if (!stored || !Array.isArray(stored.chats)) return;
    state.chats = stored.chats.filter((chat) =>
      chat && typeof chat.id === "string" && Array.isArray(chat.messages));
    state.active = state.chats.some((chat) => chat.id === stored.active) ? stored.active : null;
  } catch {
    // The local chat also works with storage disabled or after old data expires.
  }
}

function save() {
  try {
    const recent = state.chats.slice(0, 18).map((chat) => ({ ...chat, messages: chat.messages.slice(-36) }));
    localStorage.setItem(storageKey, JSON.stringify({ chats: recent, active: state.active }));
  } catch {
    // Keep the current chat in memory if the browser cannot persist it.
  }
}

function currentChat() {
  return state.chats.find((chat) => chat.id === state.active);
}

function announce(text) {
  $("announcement").textContent = text;
}

function updateComposer() {
  const busy = pending.has(state.active);
  $("send-button").disabled = busy || !question.value.trim();
  $("character-count").textContent = question.value.length + "/500";
  question.style.height = "auto";
  question.style.height = Math.min(question.scrollHeight, 130) + "px";
}

function setDrawer(open) {
  open = open && mobile.matches;
  $("sidebar").dataset.open = String(open);
  $("backdrop").hidden = !open;
  $("menu-button").setAttribute("aria-expanded", String(open));
  $("menu-button").setAttribute("aria-label", open ? "Đóng thanh bên" : "Mở thanh bên");
}

function safeUrl(raw) {
  if (typeof raw !== "string") return null;
  try {
    const url = new URL(raw);
    return (url.protocol === "https:" || url.protocol === "http:") ? url.href : null;
  } catch {
    return null;
  }
}

function sourcesFrom(response) {
  if (Array.isArray(response.sources) && response.sources.length) return response.sources;
  const url = safeUrl(response.source_url);
  if (!url) return [];
  if (!Array.isArray(response.articles) || !response.articles.length) return [{ source_url: url }];
  return response.articles.map((article) => ({ article, source_url: url }));
}

function renderSources(panel, entries) {
  const container = document.createElement("div");
  container.className = "sources";
  const label = document.createElement("span");
  label.className = "source-heading";
  label.textContent = "Căn cứ";
  container.append(label);
  const seen = new Set();
  for (const source of entries || []) {
    if (!source || typeof source !== "object") continue;
    const href = safeUrl(source.source_url || source.url);
    const article = source.article == null ? "" : String(source.article);
    const key = href + "|" + article;
    if (!href || seen.has(key)) continue;
    seen.add(key);
    const link = document.createElement("a");
    link.href = href;
    link.rel = "noopener noreferrer";
    link.target = "_blank";
    const title = typeof source.title === "string" ? source.title : "";
    link.textContent = [
      article && (/^Điều\s/i.test(article) ? article : "Điều " + article),
      title,
    ].filter(Boolean).join(" · ") || "Văn bản nguồn";
    container.append(link);
  }
  if (seen.size) panel.append(container);
}

function createMessage(message, chat, index) {
  const node = document.createElement("article");
  const isUser = message.role === "user";
  node.className = "message " + (isUser ? "user" : "assistant");
  if (message.status) node.dataset.status = message.status;

  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.setAttribute("aria-hidden", "true");
  avatar.textContent = "§";

  const panel = document.createElement("div");
  panel.className = "message-panel";
  const label = document.createElement("span");
  label.className = "message-label";
  label.textContent = isUser ? "Bạn" : "Trợ lý Luật";
  const body = document.createElement("p");
  body.className = "message-text";
  body.textContent = message.content;
  panel.append(label, body);
  if (!isUser) {
    renderSources(panel, message.sources);
    if (message.nextSteps?.length || message.followUp) {
      const guidance = document.createElement("section");
      guidance.className = "message-guidance";
      if (message.nextSteps?.length) {
        const title = document.createElement("h3");
        title.textContent = "Bước tiếp theo";
        const steps = document.createElement("ol");
        for (const text of message.nextSteps) {
          const step = document.createElement("li");
          step.textContent = text;
          steps.append(step);
        }
        guidance.append(title, steps);
      }
      if (message.followUp) {
        const title = document.createElement("h3");
        title.textContent = "Thông tin cần làm rõ";
        const prompt = document.createElement("p");
        prompt.textContent = message.followUp;
        guidance.append(title, prompt);
      }
      panel.append(guidance);
    }
    if (message.answerMode === "reference" && message.status === "answer") {
      const mode = document.createElement("div");
      mode.className = "answer-mode";
      mode.textContent = "Trả lời từ kho tham khảo";
      panel.append(mode);
    }
    if (message.status === "error" && index === chat.messages.length - 1 && chat.messages[index - 1]?.role === "user") {
      const retry = document.createElement("button");
      retry.type = "button";
      retry.className = "retry";
      retry.textContent = "Thử lại";
      retry.addEventListener("click", () => {
        const previous = chat.messages[index - 1].content;
        chat.messages.splice(index - 1, 2);
        send(previous);
      });
      panel.append(retry);
    }
  }

  node.append(avatar, panel);
  return node;
}

function renderHistory() {
  const list = $("history-list");
  list.replaceChildren();
  $("history-empty").hidden = state.chats.length > 0;
  for (const chat of state.chats) {
    const item = document.createElement("li");
    const open = document.createElement("button");
    open.type = "button";
    open.className = "history-item";
    open.textContent = chat.title;
    open.title = chat.title;
    if (chat.id === state.active) open.setAttribute("aria-current", "true");
    open.addEventListener("click", () => {
      state.active = chat.id;
      question.value = "";
      save();
      setDrawer(false);
      render();
      question.focus();
    });
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "delete-chat";
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Xóa cuộc trò chuyện " + chat.title);
    remove.addEventListener("click", () => {
      pending.get(chat.id)?.abort();
      pending.delete(chat.id);
      state.chats = state.chats.filter((item) => item.id !== chat.id);
      if (chat.id === state.active) state.active = null;
      save();
      render();
      (mobile.matches && $("sidebar").dataset.open === "true" ? $("new-chat") : question).focus();
    });
    item.append(open, remove);
    list.append(item);
  }
}

function render({ scroll = true } = {}) {
  const chat = currentChat();
  const log = $("messages");
  const busy = pending.has(state.active);
  $("welcome").hidden = Boolean(chat?.messages.length);
  log.hidden = !chat?.messages.length;
  log.replaceChildren();
  if (chat) {
    for (const [index, message] of chat.messages.entries()) {
      log.append(createMessage(message, chat, index));
    }
    if (busy) {
      const typing = createMessage({ role: "assistant", content: "Đang tra cứu và soạn câu trả lời…" }, chat, -1);
      typing.classList.add("loading");
      log.append(typing);
    }
  }
  renderHistory();
  updateComposer();
  if (scroll) {
    window.requestAnimationFrame(() => {
      const container = $("conversation");
      container.scrollTop = container.scrollHeight;
    });
  }
}

function id() {
  return globalThis.crypto?.randomUUID?.() || Date.now().toString(36) + "-" + Math.random().toString(36).slice(2);
}

async function send(input) {
  const text = input.trim();
  if (!text || text.length > 500 || pending.has(state.active)) return;
  let chat = currentChat();
  if (!chat) {
    chat = { id: id(), title: text.replace(/\s+/g, " "), messages: [] };
    state.chats.unshift(chat);
    state.active = chat.id;
  }
  const history = chat.messages.filter((message) => message.status !== "error").slice(-6)
    .map(({ role, content, followUp }) => ({ role, content: content.slice(0, 1500), follow_up: followUp }));
  chat.messages.push({ role: "user", content: text });
  question.value = "";
  const controller = new AbortController();
  pending.set(chat.id, controller);
  save();
  render();
  announce("Đang tìm câu trả lời");
  const timer = setTimeout(() => controller.abort(), 180000);
  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question: text, history }),
      signal: controller.signal,
    });
    if (!response.ok) throw new Error("HTTP " + response.status);
    const result = await response.json();
    const content = result.answer || result.message;
    if (!["answer", "clarify", "no_match"].includes(result.status) || typeof content !== "string" || !content.trim()) {
      throw new Error("unexpected response");
    }
    chat.messages.push({ role: "assistant", content, status: result.status, sources: sourcesFrom(result),
      answerMode: result.answer_mode, nextSteps: result.next_steps, followUp: result.follow_up });
  } catch {
    if (state.chats.includes(chat)) {
      chat.messages.push({ role: "assistant", status: "error",
        content: "Chưa nhận được câu trả lời. Kiểm tra máy chủ chatbot rồi thử lại." });
    }
  } finally {
    clearTimeout(timer);
    pending.delete(chat.id);
    save();
    if (state.active === chat.id) {
      render();
      announce(chat.messages.at(-1)?.status === "error" ? "Không nhận được câu trả lời" : "Đã có phản hồi");
    }
  }
}

$("composer").addEventListener("submit", (event) => {
  event.preventDefault();
  send(question.value);
});
question.addEventListener("input", updateComposer);
question.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
    event.preventDefault();
    send(question.value);
  }
});
$("suggestions").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-prompt]");
  if (!button) return;
  question.value = button.dataset.prompt;
  updateComposer();
  question.focus();
});
$("new-chat").addEventListener("click", () => {
  state.active = null;
  question.value = "";
  save();
  setDrawer(false);
  render({ scroll: false });
  $("conversation").scrollTop = 0;
  announce("Đã mở cuộc trò chuyện mới");
  question.focus();
});
$("menu-button").addEventListener("click", () => {
  const open = $("sidebar").dataset.open !== "true";
  setDrawer(open);
  if (open) $("new-chat").focus();
});
$("backdrop").addEventListener("click", () => {
  setDrawer(false);
  $("menu-button").focus();
});
document.addEventListener("keydown", (event) => {
  if ($("sidebar").dataset.open !== "true") return;
  if (event.key === "Escape") {
    setDrawer(false);
    $("menu-button").focus();
  } else if (event.key === "Tab") {
    const focusable = [$("menu-button"), ...$("sidebar").querySelectorAll("button, summary")];
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }
});
mobile.addEventListener("change", () => setDrawer(false));

async function updateHealth() {
  try {
    const response = await fetch("/api/health", { cache: "no-store", signal: AbortSignal.timeout(5000) });
    if (response.status === 404) return;
    const result = await response.json();
    if (!response.ok || ["offline", "error", "unavailable"].includes(result.status)) throw new Error("offline");
    $("service").dataset.state = "ready";
    $("service-label").textContent = result.generator_ready ? "RAG sẵn sàng" : "Tra cứu sẵn sàng";
    $("service").title = typeof result.knowledge_count === "number"
      ? "Số mục tra cứu: " + result.knowledge_count
      : "Đã kết nối máy chủ";
  } catch {
    $("service").dataset.state = "offline";
    $("service-label").textContent = "Mất kết nối";
  }
}

restore();
render({ scroll: Boolean(currentChat()?.messages.length) });
updateHealth();
window.addEventListener("focus", updateHealth);
