import asyncio
import json
from typing import Optional
from datetime import datetime

from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger

from src.services.llm import llm_service, Message
from src.services.asr import asr_service
from src.services.tts import tts_service
from src.services.live import live_manager, LiveMessage


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket连接建立，当前连接数: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket连接断开，当前连接数: {len(self.active_connections)}")

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"发送消息失败: {e}")

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"广播消息失败: {e}")


manager = ConnectionManager()


async def handle_danmu_for_websocket(message: LiveMessage):
    await manager.broadcast({
        "type": "danmu",
        "data": message.to_dict(),
    })


live_manager.add_message_handler(handle_danmu_for_websocket)


async def process_voice_interaction(websocket: WebSocket, audio_data: bytes):
    try:
        await manager.send_personal_message(
            {"type": "status", "data": "processing_asr"},
            websocket
        )
        
        transcription = await asr_service.transcribe(audio_data)
        
        await manager.send_personal_message(
            {"type": "transcription", "data": transcription.text},
            websocket
        )
        
        await manager.send_personal_message(
            {"type": "status", "data": "processing_llm"},
            websocket
        )
        
        response = await llm_service.chat_with_context(transcription.text)
        
        await manager.send_personal_message(
            {"type": "llm_response", "data": response.content},
            websocket
        )
        
        await manager.send_personal_message(
            {"type": "status", "data": "processing_tts"},
            websocket
        )
        
        import base64
        tts_result = await tts_service.synthesize(response.content)
        audio_base64 = base64.b64encode(tts_result.audio_data).decode()
        
        await manager.send_personal_message(
            {
                "type": "tts_result",
                "data": {
                    "audio": audio_base64,
                    "content_type": tts_result.content_type,
                }
            },
            websocket
        )
        
        await manager.send_personal_message(
            {"type": "status", "data": "idle"},
            websocket
        )
        
    except Exception as e:
        logger.error(f"语音交互处理错误: {e}")
        await manager.send_personal_message(
            {"type": "error", "data": str(e)},
            websocket
        )


async def websocket_handler(websocket: WebSocket):
    await manager.connect(websocket)
    
    try:
        await manager.send_personal_message(
            {
                "type": "connected",
                "data": {
                    "message": "已连接到AI虚拟主播服务",
                    "timestamp": datetime.now().isoformat(),
                }
            },
            websocket
        )
        
        while True:
            try:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                msg_type = message.get("type")
                msg_data = message.get("data", {})
                
                if msg_type == "chat":
                    response = await llm_service.chat_with_context(
                        msg_data.get("message", ""),
                        stream=msg_data.get("stream", False),
                    )
                    
                    if msg_data.get("stream", False):
                        full_response = ""
                        async for chunk in response:
                            full_response += chunk
                            await manager.send_personal_message(
                                {"type": "chat_stream", "data": chunk},
                                websocket
                            )
                        await manager.send_personal_message(
                            {"type": "chat_complete", "data": full_response},
                            websocket
                        )
                    else:
                        await manager.send_personal_message(
                            {"type": "chat_response", "data": response.content},
                            websocket
                        )
                
                elif msg_type == "voice":
                    import base64
                    audio_data = base64.b64decode(msg_data.get("audio", ""))
                    await process_voice_interaction(websocket, audio_data)
                
                elif msg_type == "tts":
                    import base64
                    tts_result = await tts_service.synthesize(msg_data.get("text", ""))
                    audio_base64 = base64.b64encode(tts_result.audio_data).decode()
                    
                    await manager.send_personal_message(
                        {
                            "type": "tts_result",
                            "data": {
                                "audio": audio_base64,
                                "content_type": tts_result.content_type,
                            }
                        },
                        websocket
                    )
                
                elif msg_type == "clear_context":
                    llm_service.clear_context()
                    await manager.send_personal_message(
                        {"type": "context_cleared", "data": "对话上下文已清除"},
                        websocket
                    )
                
                elif msg_type == "ping":
                    await manager.send_personal_message(
                        {"type": "pong", "data": datetime.now().isoformat()},
                        websocket
                    )
                
                else:
                    await manager.send_personal_message(
                        {"type": "error", "data": f"未知消息类型: {msg_type}"},
                        websocket
                    )
                    
            except json.JSONDecodeError:
                await manager.send_personal_message(
                    {"type": "error", "data": "无效的JSON格式"},
                    websocket
                )
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket错误: {e}")
        manager.disconnect(websocket)
