# AI 聊天机器人 🤖

一个基于 **Flask + 智谱 AI (GLM)** 的全栈聊天应用，支持流式打字机效果与服务端多轮对话历史。

**API Key 在浏览器内设置弹窗中填写**，无需编辑任何配置文件。

## ✨ 功能

- 💬 简洁现代的聊天 UI（用户/助手气泡、渐变色、响应式）
- ⚡ **流式输出**（Server-Sent Events）— 逐字显示 AI 回复
- 🧠 **多轮对话** — 服务端按 `session_id` 维护上下文，刷新页面不丢失
- 🛑 **中途停止** — 长回答可随时点击"停止"按钮
- 🗑️ **清空对话** — 一键重置当前会话
- 🔑 **可视化配置** — 首次打开自动弹出设置窗口填 API Key、选模型
- 🛡️ **错误兜底** — API 错误、超时、网络中断都有友好提示

## 📁 项目结构

```
chatbot/
├── app.py              # Flask 入口、路由、SSE 生成器
├── requirements.txt    # 依赖 (flask + zhipuai + python-dotenv)
├── .env.example        # 可选环境变量（通常不需要改）
├── .gitignore
├── templates/
│   └── index.html      # 聊天页面 + 设置弹窗
├── static/
│   ├── style.css       # 样式
│   └── chat.js         # 弹窗逻辑 + fetch + SSE 解析
└── README.md
```

## 🚀 快速开始

### 1. 申请智谱 API Key

1. 打开 [智谱 AI 开放平台](https://bigmodel.cn/)
2. 注册并完成实名
3. 进入 [API Keys 页面](https://bigmodel.cn/usercenter/apikeys) → 点击"添加新的 API Key"
4. 复制生成的 key（格式形如 `1234567890.abcdefghijklmnop`）
5. 新用户通常会赠送 **2000 万 token** 免费额度，`glm-4-flash` 模型永久免费

### 2. 安装依赖

需要 **Python 3.9+**（推荐 3.11）。

```powershell
cd "c:\Users\Administrator\徐子沐\chatbot"

python -m venv .venv
.\.venv\Scripts\activate

pip install -r requirements.txt
```

### 3. 启动服务

```powershell
python app.py
```

看到 `Running on http://127.0.0.1:5000` 即启动成功。

### 4. 配置 + 开始对话

1. 浏览器访问 **http://localhost:5000**
2. 首次打开会自动弹出"⚙️ 设置"窗口
3. 粘贴你的智谱 API Key，选择模型，点击「保存」
4. 立即在输入框开始对话，AI 回复以打字机效果逐字出现

> 配置信息只保存在你**当前浏览器**的 localStorage 里，不会上传到除智谱 API 之外的任何地方。

## 🎮 使用说明

- **Enter** = 发送消息
- **Shift + Enter** = 换行
- 右上角 **⚙️ 设置** = 随时修改 API Key / 模型 / 系统提示
- 工具栏 **停止** 按钮 = 中断当前生成
- 工具栏 **清空对话** 按钮 = 重置当前会话历史
- 设置弹窗左下角 **清空全部本地数据** = 一键擦除 localStorage 中的 key、配置、会话 ID

## 🔌 API 接口

### `POST /api/chat`

发起对话流（SSE）。

请求体：
```json
{
  "session_id": "uuid-xxx",
  "message": "你好",
  "api_key": "1234567890.xxxxxxxx",     // 必填（除非服务端 .env 配了 ZHIPUAI_API_KEY）
  "base_url": "https://open.bigmodel.cn/api/paas/v4/",  // 可选
  "model": "glm-4-flash",               // 可选
  "system": "你是一个助手"               // 可选
}
```

响应：`Content-Type: text/event-stream`，事件格式：
```
data: {"type":"start"}
data: {"type":"delta","text":"你"}
data: {"type":"delta","text":"好"}
data: {"type":"done"}
```

错误时：
```
data: {"type":"error","message":"..."}
```

### `POST /api/clear`

清空指定 session 的历史。请求体：`{"session_id":"..."}` → `{"ok":true}`

### `GET /api/health`

健康检查。返回 `{"ok":true,"model":"glm-4-flash","base_url":"...","env_fallback":false}`。
**绝不返回 API Key**。

## ⚙️ 可配置项

### 浏览器侧（推荐，普通用户）

在"⚙️ 设置"弹窗里设置：

| 字段 | 说明 |
|---|---|
| **API Key** | 智谱 API Key（必填，存 localStorage）|
| **API Base URL** | 默认 `https://open.bigmodel.cn/api/paas/v4/`，可改成其他 OpenAI 兼容服务地址 |
| **模型** | 下拉选择 `glm-4-flash` / `glm-4-air` / `glm-4-airx` / `glm-4-plus` / `glm-4-long` |
| **系统提示** | 可选；留空使用默认（友好中文助手）|
| **单次最大 Token** | 64 - 8192，默认 1024 |

### 服务端侧（可选，进阶用户）

编辑 `.env`：

| 变量 | 作用 |
|---|---|
| `ZHIPUAI_API_KEY` | 仅当浏览器未配置时作为 fallback；填了表示用这把 key 服务所有访客 |
| `ZHIPUAI_BASE_URL` | 默认 Base URL |
| `ZHIPUAI_MODEL` | 默认模型 |
| `ZHIPUAI_SYSTEM` | 默认系统提示 |
| `ZHIPUAI_MAX_TOKENS` | 默认 max_tokens |
| `MAX_TURNS` | 服务端保留的对话轮数（默认 10）|

## 🤖 可用模型

| 模型 | 价格 | 适用场景 |
|---|---|---|
| `glm-4-flash` | **免费** | 日常对话、入门测试（默认） |
| `glm-4-air` | 0.0005 元/千 token | 轻量任务 |
| `glm-4-airx` | 0.5 元/千 token | 高速响应 |
| `glm-4-plus` | 0.05 元/千 token | 复杂推理 |
| `glm-4-long` | 0.001 元/千 token | 长文本（1M 上下文）|

在 [智谱价格页](https://bigmodel.cn/pricing) 查看完整列表。

## 🔄 切换到其他 OpenAI 兼容服务

在设置弹窗里改两项即可，无需改代码：

| 服务 | Base URL | Model 示例 |
|---|---|---|
| 智谱 | `https://open.bigmodel.cn/api/paas/v4/` | `glm-4-flash` |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` |
| 月之暗面 | `https://api.moonshot.cn/v1` | `moonshot-v1-8k` |
| 硅基流动 | `https://api.siliconflow.cn/v1` | `Qwen/Qwen2.5-7B-Instruct` |

## ⚠️ 注意事项

- **localStorage 存储**：API Key 存在你浏览器本地，明文可见。**不要在公用电脑使用**；离开电脑前点"清空全部本地数据"
- **内存会话**：对话历史保存在 Flask 进程内存中，**重启服务即丢失**
- **无服务端鉴权**：任何能访问 `http://localhost:5000` 的人都能调 AI（消耗你浏览器的 key） — 适合本地使用
- **生产部署**：建议加 Nginx 反代 + 鉴权；如要无浏览器填 key，编辑 `.env` 设置 `ZHIPUAI_API_KEY`

## 🐛 故障排查

| 现象 | 排查 |
|---|---|
| 启动报 `ModuleNotFoundError: zhipuai` | 重新 `pip install -r requirements.txt` |
| 设置弹窗点"保存"后还是"未配置" | 浏览器禁用了 localStorage；检查隐私模式 / 站点设置 |
| 浏览器报 `[error] 401 / authentication` | API key 无效或过期；到 [智谱控制台](https://bigmodel.cn/usercenter/apikeys) 重新生成 |
| 浏览器报 `[error] 余额不足` | 免费额度用完或账户欠费，充值后再试 |
| 浏览器报 `[error] 模型不存在 / 1214` | 模型名拼写错误；检查设置里的下拉选择 |
| 浏览器报 `[error] 缺少 API Key` | 清空了 localStorage 或在隐私模式；重新打开设置填 key |
| 浏览器报 `网络错误` | 确认后端 `python app.py` 正在运行；检查能否访问智谱服务器 |
| 打字机效果卡顿 | 切换到 `glm-4-flash`；或检查本地网络到智谱的延迟 |
| 中文乱码 | 浏览器编码设为 UTF-8（默认应该是）|

## 📜 License

个人学习项目，自由使用。
