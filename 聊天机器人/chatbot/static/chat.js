// ====== DOM 引用 ======
const messagesEl = document.getElementById("messages");
const inputEl = document.getElementById("input");
const sendBtn = document.getElementById("send");
const stopBtn = document.getElementById("stop");
const clearBtn = document.getElementById("clear");
const settingsBtn = document.getElementById("settings");
const keyStatusEl = document.getElementById("key-status");
const modelTagEl = document.getElementById("model-tag");
const turnCounterEl = document.getElementById("turn-counter");

const modal = document.getElementById("settings-modal");
const apiKeyInput = document.getElementById("api-key");
const baseUrlInput = document.getElementById("base-url");
const modelInput = document.getElementById("model");
const systemInput = document.getElementById("system-prompt");
const maxTokensInput = document.getElementById("max-tokens");
const toggleKeyBtn = document.getElementById("toggle-key");
const saveBtn = document.getElementById("save-settings");
const resetBtn = document.getElementById("reset-data");

// ====== 存储键 ======
const SESSION_KEY = "chatbot.session_id";
const CONFIG_KEY = "chatbot.config";

// ====== 会话 ID ======
function getSessionId() {
    let id = localStorage.getItem(SESSION_KEY);
    if (!id) {
        if (window.crypto && crypto.randomUUID) {
            id = crypto.randomUUID();
        } else {
            id = "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
                const r = (Math.random() * 16) | 0;
                const v = c === "x" ? r : (r & 0x3) | 0x8;
                return v.toString(16);
            });
        }
        localStorage.setItem(SESSION_KEY, id);
    }
    return id;
}

const sessionId = getSessionId();

// ====== 配置（localStorage，可选）======
const DEFAULT_CONFIG = {
    api_key: "",
    base_url: "https://open.bigmodel.cn/api/paas/v4/",
    model: "glm-4-flash",
    system: "",
    max_tokens: 1024,
};

function loadConfig() {
    try {
        const raw = localStorage.getItem(CONFIG_KEY);
        if (!raw) return { ...DEFAULT_CONFIG };
        const parsed = JSON.parse(raw);
        return { ...DEFAULT_CONFIG, ...parsed };
    } catch (_) {
        return { ...DEFAULT_CONFIG };
    }
}

function saveConfig(cfg) {
    localStorage.setItem(CONFIG_KEY, JSON.stringify(cfg));
    refreshKeyStatus();
    refreshModelTag();
}

let config = loadConfig();

// ====== 轮次计数 ======
const MAX_TURNS = 10;  // 与服务端 .env 的 MAX_TURNS 保持一致
let turnCount = 0;

function renderTurnCounter() {
    if (!turnCounterEl) return;
    turnCounterEl.textContent = `第 ${turnCount} / ${MAX_TURNS} 轮`;
    turnCounterEl.classList.remove("turn-warning", "turn-max");
    if (turnCount >= MAX_TURNS) {
        turnCounterEl.classList.add("turn-max");
        turnCounterEl.title = "已达上限，之后的对话会「挤压」掉最早的记忆";
    } else if (turnCount >= MAX_TURNS - 3) {
        turnCounterEl.classList.add("turn-warning");
        turnCounterEl.title = `还剩 ${MAX_TURNS - turnCount} 轮上下文额度`;
    } else {
        turnCounterEl.title = "对话轮数（1 轮 = 1 次提问 + 1 次回复）";
    }
}

function incrementTurn() {
    turnCount++;
    renderTurnCounter();
}

function resetTurn() {
    turnCount = 0;
    renderTurnCounter();
}

// ====== 服务端配置（用于状态显示）======
// 后端在 .env 里是否配了 key —— 决定状态徽章文案
let serverHasKey = false;
let serverModel = "glm-4-flash";

async function fetchServerInfo() {
    try {
        const r = await fetch("/api/health");
        if (!r.ok) return;
        const j = await r.json();
        serverHasKey = !!j.env_fallback;
        serverModel = j.model || serverModel;
        refreshKeyStatus();
        refreshModelTag();
    } catch (_) {
        // 后端没起来也无所谓，不影响主流程
    }
}

// ====== 状态展示 ======
function refreshKeyStatus() {
    if (config.api_key && serverHasKey) {
        keyStatusEl.textContent = "● 已配置";
        keyStatusEl.className = "key-status key-ok";
        keyStatusEl.title = "浏览器和服务器都配置了 Key，浏览器优先";
    } else if (config.api_key) {
        keyStatusEl.textContent = "● 已配置 (浏览器)";
        keyStatusEl.className = "key-status key-ok";
        keyStatusEl.title = "使用浏览器保存的 Key";
    } else if (serverHasKey) {
        keyStatusEl.textContent = "● 已配置 (.env)";
        keyStatusEl.className = "key-status key-ok";
        keyStatusEl.title = "使用服务器 .env 中的 Key（推荐）";
    } else {
        keyStatusEl.textContent = "● 未配置";
        keyStatusEl.className = "key-status key-missing";
        keyStatusEl.title = "请在服务器 .env 中配置 ZHIPUAI_API_KEY，或点“⚙️ 设置”";
    }
    // 不再根据 key 状态禁用输入框 —— 服务端会用 .env fallback
}

function refreshModelTag() {
    modelTagEl.textContent = config.model || serverModel;
}

// ====== UI 辅助 ======
function appendBubble(role, text = "") {
    const wrap = document.createElement("div");
    wrap.className = `bubble ${role}`;
    const content = document.createElement("div");
    content.className = "bubble-content";
    content.textContent = text;
    wrap.appendChild(content);
    messagesEl.appendChild(wrap);
    scrollToBottom();
    return { wrap, content };
}

function setBubbleText(contentEl, text) {
    contentEl.textContent = text;
    scrollToBottom();
}

function setBubbleError(contentEl, message) {
    const wrap = contentEl.parentElement;
    wrap.classList.remove("streaming");
    wrap.classList.add("error");
    setBubbleText(contentEl, `⚠️ ${message}`);
}

function scrollToBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
}

function setBusy(busy) {
    inputEl.disabled = busy;
    sendBtn.disabled = busy;
    sendBtn.classList.toggle("hidden", busy);
    stopBtn.classList.toggle("hidden", !busy);
}

// ====== 模态框控制（可选的高级覆盖功能）======
function openSettings() {
    apiKeyInput.value = config.api_key || "";
    baseUrlInput.value = config.base_url || DEFAULT_CONFIG.base_url;
    modelInput.value = config.model || serverModel || DEFAULT_CONFIG.model;
    systemInput.value = config.system || "";
    maxTokensInput.value = config.max_tokens || DEFAULT_CONFIG.max_tokens;
    apiKeyInput.type = "password";
    modal.classList.remove("hidden");
    setTimeout(() => apiKeyInput.focus(), 50);
}

function closeSettings() {
    modal.classList.add("hidden");
}

function commitSettings() {
    const newCfg = {
        api_key: apiKeyInput.value.trim(),
        base_url: baseUrlInput.value.trim() || DEFAULT_CONFIG.base_url,
        model: modelInput.value || DEFAULT_CONFIG.model,
        system: systemInput.value.trim(),
        max_tokens: parseInt(maxTokensInput.value, 10) || DEFAULT_CONFIG.max_tokens,
    };
    saveConfig(newCfg);
    closeSettings();
}

settingsBtn.addEventListener("click", openSettings);
saveBtn.addEventListener("click", commitSettings);

modal.querySelectorAll("[data-close]").forEach((el) => {
    el.addEventListener("click", closeSettings);
});

document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !modal.classList.contains("hidden")) {
        closeSettings();
    }
});

toggleKeyBtn.addEventListener("click", () => {
    apiKeyInput.type = apiKeyInput.type === "password" ? "text" : "password";
});

resetBtn.addEventListener("click", () => {
    if (!confirm("确定要清空浏览器保存的 Key、配置和会话 ID？\n\n（服务器的 .env 不会被清除）")) return;
    localStorage.removeItem(CONFIG_KEY);
    localStorage.removeItem(SESSION_KEY);
    config = { ...DEFAULT_CONFIG };
    refreshKeyStatus();
    refreshModelTag();
    resetTurn();
    messagesEl.innerHTML = "";
    appendBubble("assistant", "已清空浏览器本地数据。刷新页面后会话 ID 会重新生成。");
    closeSettings();
});

// ====== 发送消息（fetch + SSE 解析）======
let abortController = null;

async function sendMessage(text) {
    setBusy(true);
    appendBubble("user", text);
    const { wrap: assistantWrap, content: assistantContent } = appendBubble("assistant", "");
    assistantWrap.classList.add("streaming");

    abortController = new AbortController();

    // 把 localStorage 配置发过去；后端会优先用它，没有则用 .env fallback
    const reqBody = {
        session_id: sessionId,
        message: text,
        api_key: config.api_key,     // 空字符串时后端会走 .env
        base_url: config.base_url,
        model: config.model,
        system: config.system,
    };

    let resp;
    try {
        resp = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(reqBody),
            signal: abortController.signal,
        });
    } catch (err) {
        if (err.name === "AbortError") {
            setBubbleText(assistantContent, assistantContent.textContent + " [已停止]");
        } else {
            setBubbleError(assistantContent, `网络错误: ${err.message}`);
        }
        assistantWrap.classList.remove("streaming");
        setBusy(false);
        return;
    }

    if (!resp.ok || !resp.body) {
        let errMsg = `HTTP ${resp.status}`;
        try {
            const j = await resp.json();
            if (j.error) errMsg = j.error;
        } catch (_) {}
        setBubbleError(assistantContent, errMsg);
        assistantWrap.classList.remove("streaming");
        setBusy(false);
        return;
    }

    const reader = resp.body.getReader();
    const decoder = new TextDecoder("utf-8");
    let buffer = "";
    let fullText = "";

    try {
        while (true) {
            const { value, done } = await reader.read();
            if (done) break;
            buffer += decoder.decode(value, { stream: true });

            let idx;
            while ((idx = buffer.indexOf("\n\n")) !== -1) {
                const record = buffer.slice(0, idx);
                buffer = buffer.slice(idx + 2);
                for (const line of record.split("\n")) {
                    if (!line.startsWith("data:")) continue;
                    const payload = line.slice(5).trim();
                    if (!payload) continue;
                    let evt;
                    try { evt = JSON.parse(payload); } catch (_) { continue; }
                    if (evt.type === "delta") {
                        fullText += evt.text;
                        setBubbleText(assistantContent, fullText);
                    } else if (evt.type === "error") {
                        setBubbleError(assistantContent, evt.message || "unknown error");
                    }
                }
            }
        }
    } catch (err) {
        if (err.name !== "AbortError") {
            setBubbleError(assistantContent, `流中断: ${err.message}`);
        }
    } finally {
        assistantWrap.classList.remove("streaming");
        setBusy(false);
        abortController = null;
    }
}

// ====== 事件绑定 ======
function handleSend() {
    const text = inputEl.value.trim();
    if (!text || inputEl.disabled) return;
    inputEl.value = "";
    autoResize();
    sendMessage(text);
}

function autoResize() {
    inputEl.style.height = "auto";
    inputEl.style.height = Math.min(inputEl.scrollHeight, 160) + "px";
}

sendBtn.addEventListener("click", handleSend);
stopBtn.addEventListener("click", () => { if (abortController) abortController.abort(); });

clearBtn.addEventListener("click", async () => {
    if (!confirm("确定清空当前对话？此操作不可撤销。")) return;
    try {
        await fetch("/api/clear", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ session_id: sessionId }),
        });
    } catch (_) {}
    messagesEl.innerHTML = "";
    appendBubble("assistant", "对话已清空。我们重新开始吧！");
});

inputEl.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleSend();
    }
});

inputEl.addEventListener("input", autoResize);

// ====== 初始化 ======
refreshKeyStatus();
refreshModelTag();
renderTurnCounter();
fetchServerInfo();
