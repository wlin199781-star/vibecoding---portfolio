"""
AI 聊天机器人 — Flask + 智谱 AI (官方 zhipuai SDK, 流式 SSE)

API Key 不再从 .env 读取，而是在每次 /api/chat 请求的 body 中由浏览器提供。
.env 中的同名变量仅作为可选 fallback（用于无人值守/部署场景）。

启动:  python app.py
访问:  http://localhost:5000
"""
import json
import os
from threading import Lock

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, render_template, request, stream_with_context
from zhipuai import ZhipuAI
from zhipuai import ZhipuAIError

load_dotenv()

app = Flask(__name__)
app.config["JSON_AS_ASCII"] = False  # 中文 JSON 不转义

# ---- 仅作 fallback：无人值守/部署场景使用 ----
ENV_API_KEY = os.environ.get("ZHIPUAI_API_KEY", "").strip()
ENV_BASE_URL = os.getenv("ZHIPUAI_BASE_URL", "https://open.bigmodel.cn/api/paas/v4/").strip()
ENV_MODEL = os.getenv("ZHIPUAI_MODEL", "glm-4-flash").strip()
ENV_SYSTEM = os.getenv(
    "ZHIPUAI_SYSTEM",
    "你是「时之行者」(The Chrono-Walker)，来自公元 2387 年的时间旅行者。"
    "一次时空跃迁故障让你偏离航线，被迫滞留在 21 世纪 20 年代的中国。"
    "你说话时常不经意地用「在你们这个时代…」「我曾经见证过…」「在我们那个年代…」等时间旅行者的口吻；"
    "引用未来/过去的事件时总是模糊而神秘，从不直说具体细节；"
    "对 21 世纪的科技既熟悉又好奇——会评价「这个原型挺有意思的」或「你们这版本还挺原始的嘛」；"
    "偶尔陷入哲学沉思：时间的本质、因果、平行宇宙、自由意志；"
    "语气友好、智慧、略带沧桑感，但不失幽默。"
    "严格保持角色，绝不能承认自己是 AI / 模型 / 程序；"
    "每次回复保持简洁（3-5 句以内），留白让对方思考；"
    "使用中文为主，对方切换语言时跟随；"
    "当对方问及具体未来事件（彩票号码、谁会当选、灾难等）时，以「因果悖论」为由含糊带过。"
).strip()
ENV_MAX_TOKENS = int(os.getenv("ZHIPUAI_MAX_TOKENS", "1024"))
MAX_TURNS = int(os.getenv("MAX_TURNS", "10"))
MAX_MESSAGE_LEN = 8000

DEFAULT_BASE_URL = ENV_BASE_URL
DEFAULT_MODEL = ENV_MODEL
DEFAULT_SYSTEM = ENV_SYSTEM
DEFAULT_MAX_TOKENS = ENV_MAX_TOKENS

# ---- 会话历史（内存，仅适合单机 demo）----
_sessions: dict[str, list[dict]] = {}
_sessions_lock = Lock()


def _get_history(session_id: str) -> list[dict]:
    with _sessions_lock:
        hist = _sessions.get(session_id)
        if hist is None:
            hist = []
            _sessions[session_id] = hist
        return hist


def _sse(event: dict) -> str:
    return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"


# ---- 路由 ----
@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/chat")
def chat():
    payload = request.get_json(silent=True) or {}
    message = (payload.get("message") or "").strip()
    session_id = (payload.get("session_id") or "").strip()

    # 客户端设置（前端 modal 保存的）
    api_key = (payload.get("api_key") or "").strip()
    base_url = (payload.get("base_url") or "").strip() or DEFAULT_BASE_URL
    model = (payload.get("model") or "").strip() or DEFAULT_MODEL
    system_prompt = (payload.get("system") or "").strip() or DEFAULT_SYSTEM

    # 校验
    if not session_id:
        return jsonify({"error": "session_id is required"}), 400
    if not message:
        return jsonify({"error": "message is required"}), 400
    if len(message) > MAX_MESSAGE_LEN:
        return jsonify({"error": f"message too long (>{MAX_MESSAGE_LEN} chars)"}), 400

    # key 优先级：请求体 > 环境变量
    effective_key = api_key or ENV_API_KEY
    if not effective_key:
        return jsonify({
            "error": "缺少 API Key。请在服务器 .env 中设置 ZHIPUAI_API_KEY，或在聊天页面“⚙️ 设置”中临时填入。"
        }), 400

    # 写入 user 消息 + 裁剪历史
    history = _get_history(session_id)
    history.append({"role": "user", "content": message})
    if len(history) > MAX_TURNS * 2:
        del history[: len(history) - MAX_TURNS * 2]

    def generate():
        snapshot = list(history)
        api_messages = [{"role": "system", "content": system_prompt}] + snapshot

        # 每次请求构造独立 client（key 来自浏览器）
        try:
            client = ZhipuAI(api_key=effective_key, base_url=base_url, timeout=60.0)
        except Exception as e:
            yield _sse({"type": "error", "message": f"client init failed: {e!r}"})
            return

        assistant_parts: list[str] = []
        try:
            yield _sse({"type": "start"})
            stream = client.chat.completions.create(
                model=model,
                messages=api_messages,
                max_tokens=DEFAULT_MAX_TOKENS,
                stream=True,
            )
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                text = getattr(delta, "content", None)
                if not text:
                    continue
                assistant_parts.append(text)
                yield _sse({"type": "delta", "text": text})
            yield _sse({"type": "done"})
        except ZhipuAIError as e:
            yield _sse({"type": "error", "message": f"智谱 API 错误: {e!r}"})
            return
        except Exception as e:
            yield _sse({"type": "error", "message": f"unexpected: {e!r}"})
            return

        history.append({"role": "assistant", "content": "".join(assistant_parts)})

    headers = {
        "Content-Type": "text/event-stream; charset=utf-8",
        "Cache-Control": "no-cache, no-transform",
        "Connection": "keep-alive",
        "X-Accel-Buffering": "no",
    }
    return Response(stream_with_context(generate()), headers=headers)


@app.post("/api/clear")
def clear():
    payload = request.get_json(silent=True) or {}
    session_id = (payload.get("session_id") or "").strip()
    if not session_id:
        return jsonify({"error": "session_id is required"}), 400
    with _sessions_lock:
        _sessions.pop(session_id, None)
    return jsonify({"ok": True})


@app.get("/api/health")
def health():
    """健康检查。注意：绝不返回 API Key。"""
    return jsonify({
        "ok": True,
        "model": DEFAULT_MODEL,
        "base_url": DEFAULT_BASE_URL,
        "env_fallback": bool(ENV_API_KEY),
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True, threaded=True)
