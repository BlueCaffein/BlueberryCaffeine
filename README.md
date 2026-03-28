# BlueberryCaffeine - AI虚拟主播后端

一个功能完整的AI虚拟主播后端项目，支持语音交互、大模型对话、直播弹幕互动等核心功能。

## 功能特性

- **大模型对话**: 支持OpenAI API，可配置系统提示词，支持上下文记忆
- **语音识别 (ASR)**: 基于OpenAI Whisper，支持多语言语音转文字
- **语音合成 (TTS)**: 基于OpenAI TTS，支持多种声音选择
- **直播弹幕互动**: 支持B站等平台弹幕监听，自动回复观众弹幕
- **WebSocket实时通信**: 支持实时语音交互和消息推送
- **RESTful API**: 完整的HTTP API接口

## 项目结构

```
BlueberryCaffeine/
├── src/
│   ├── api/                 # API接口模块
│   │   ├── routes.py        # HTTP路由
│   │   └── websocket.py     # WebSocket处理
│   ├── core/                # 核心配置
│   │   ├── config.py        # 配置管理
│   │   └── logger.py        # 日志配置
│   ├── services/            # 服务模块
│   │   ├── llm.py           # 大模型服务
│   │   ├── asr.py           # 语音识别服务
│   │   ├── tts.py           # 语音合成服务
│   │   └── live.py          # 直播弹幕服务
│   └── main.py              # 应用入口
├── config.example.yaml      # 配置示例
├── .env.example             # 环境变量示例
├── pyproject.toml           # 项目配置
└── main.py                  # 启动入口
```

## 快速开始

### 1. 安装依赖

```bash
# 使用 uv (推荐)
uv sync

# 或使用 pip
pip install -e .
```

### 2. 配置环境

```bash
# 复制配置文件
cp config.example.yaml config.yaml
cp .env.example .env

# 编辑 .env 文件，填入你的API密钥
# OPENAI_API_KEY=your-api-key-here
```

### 3. 启动服务

```bash
python main.py
```

服务启动后访问:
- API服务: http://localhost:8000
- API文档: http://localhost:8000/docs
- WebSocket: ws://localhost:8000/ws

## API接口

### 聊天接口

```bash
# 普通聊天
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "你好", "stream": false}'

# 流式聊天
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "你好", "stream": true}'
```

### 语音识别

```bash
curl -X POST http://localhost:8000/api/v1/asr/transcribe \
  -F "file=@audio.webm"
```

### 语音合成

```bash
curl -X POST http://localhost:8000/api/v1/tts/synthesize \
  -H "Content-Type: application/json" \
  -d '{"text": "大家好，我是蓝莓！"}' \
  --output speech.mp3
```

### 直播弹幕

```bash
# 添加直播平台
curl -X POST http://localhost:8000/api/v1/live/platform/add \
  -H "Content-Type: application/json" \
  -d '{"platform": "bilibili", "room_id": "123456", "use_mock": true}'

# 启动直播监听
curl -X POST http://localhost:8000/api/v1/live/platform/start \
  -H "Content-Type: application/json" \
  -d '{"platform": "bilibili", "room_id": "123456"}'
```

## WebSocket使用

```javascript
const ws = new WebSocket('ws://localhost:8000/ws');

// 连接成功
ws.onopen = () => {
  console.log('已连接');
};

// 接收消息
ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('收到消息:', data);
};

// 发送聊天消息
ws.send(JSON.stringify({
  type: 'chat',
  data: { message: '你好', stream: false }
}));

// 发送语音消息 (base64编码)
ws.send(JSON.stringify({
  type: 'voice',
  data: { audio: 'base64-encoded-audio-data' }
}));

// 请求TTS合成
ws.send(JSON.stringify({
  type: 'tts',
  data: { text: '大家好' }
}));
```

## 配置说明

### config.yaml

```yaml
server:
  host: "0.0.0.0"
  port: 8000
  debug: true

llm:
  provider: "openai"
  model: "gpt-4o-mini"
  max_tokens: 2048
  temperature: 0.7
  system_prompt: |
    你是一个可爱的AI虚拟主播...

asr:
  provider: "openai"
  model: "whisper-1"
  language: "zh"

tts:
  provider: "openai"
  model: "tts-1"
  voice: "alloy"
  speed: 1.0

character:
  name: "蓝莓"
  personality: "活泼开朗、可爱、喜欢互动"
  greeting: "大家好，我是蓝莓！"
```

## 开发说明

### Mock模式

当未配置API Key时，系统会自动使用Mock服务，可以用于本地开发和测试:

- Mock LLM: 返回预设的回复
- Mock ASR: 返回模拟的识别结果
- Mock TTS: 返回模拟的音频数据
- Mock Live: 自动生成模拟弹幕

### 添加新的直播平台

继承 `BaseLiveService` 类并实现相应方法:

```python
from src.services.live_base import BaseLiveService, LiveMessage

class MyLiveService(BaseLiveService):
    async def connect(self):
        # 实现连接逻辑
        pass
    
    async def disconnect(self):
        # 实现断开连接逻辑
        pass
    
    async def start(self):
        # 实现启动监听逻辑
        pass
    
    async def stop(self):
        # 实现停止监听逻辑
        pass
```

## 许可证

MIT License
