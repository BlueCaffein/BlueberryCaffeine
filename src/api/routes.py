from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel
from typing import Optional
import io

from src.services.llm import llm_service, Message
from src.services.asr import asr_service
from src.services.tts import tts_service
from src.services.live import live_manager
from loguru import logger

router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    stream: bool = False
    clear_context: bool = False


class ChatResponse(BaseModel):
    response: str
    success: bool = True


class TTSRequest(BaseModel):
    text: str
    voice: Optional[str] = None


class LivePlatformRequest(BaseModel):
    platform: str
    room_id: str
    use_mock: bool = True


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        if request.clear_context:
            llm_service.clear_context()
        
        if request.stream:
            async def generate():
                async for chunk in await llm_service.chat_with_context(
                    request.message, stream=True
                ):
                    yield f"data: {chunk}\n\n"
                yield "data: [DONE]\n\n"
            
            return StreamingResponse(
                generate(),
                media_type="text/event-stream",
            )
        
        result = await llm_service.chat_with_context(request.message)
        return ChatResponse(response=result.content)
    
    except Exception as e:
        logger.error(f"聊天错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/chat/clear")
async def clear_chat():
    llm_service.clear_context()
    return {"success": True, "message": "对话上下文已清除"}


@router.post("/asr/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    language: Optional[str] = Form(None),
):
    try:
        audio_data = await file.read()
        result = await asr_service.transcribe(audio_data, language)
        return {
            "success": True,
            "text": result.text,
            "language": result.language,
        }
    except Exception as e:
        logger.error(f"语音识别错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tts/synthesize")
async def synthesize_speech(request: TTSRequest):
    try:
        result = await tts_service.synthesize(request.text, request.voice)
        return Response(
            content=result.audio_data,
            media_type=result.content_type,
            headers={
                "Content-Disposition": "attachment; filename=speech.mp3"
            }
        )
    except Exception as e:
        logger.error(f"语音合成错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/tts/synthesize-base64")
async def synthesize_speech_base64(request: TTSRequest):
    try:
        import base64
        result = await tts_service.synthesize(request.text, request.voice)
        audio_base64 = base64.b64encode(result.audio_data).decode()
        return {
            "success": True,
            "audio": audio_base64,
            "content_type": result.content_type,
        }
    except Exception as e:
        logger.error(f"语音合成错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/live/platform/add")
async def add_live_platform(request: LivePlatformRequest):
    try:
        await live_manager.add_platform(
            request.platform, 
            request.room_id, 
            request.use_mock
        )
        return {"success": True, "message": f"已添加直播间: {request.platform}_{request.room_id}"}
    except Exception as e:
        logger.error(f"添加直播平台错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/live/platform/start")
async def start_live_platform(request: LivePlatformRequest):
    try:
        await live_manager.start_platform(request.platform, request.room_id)
        return {"success": True, "message": f"已启动直播: {request.platform}_{request.room_id}"}
    except Exception as e:
        logger.error(f"启动直播错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/live/platform/stop")
async def stop_live_platform(request: LivePlatformRequest):
    try:
        await live_manager.stop_platform(request.platform, request.room_id)
        return {"success": True, "message": f"已停止直播: {request.platform}_{request.room_id}"}
    except Exception as e:
        logger.error(f"停止直播错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/live/platforms")
async def get_live_platforms():
    return live_manager.get_running_platforms()


@router.post("/live/start-all")
async def start_all_live():
    try:
        await live_manager.start_all()
        return {"success": True, "message": "已启动所有直播"}
    except Exception as e:
        logger.error(f"启动所有直播错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/live/stop-all")
async def stop_all_live():
    try:
        await live_manager.stop_all()
        return {"success": True, "message": "已停止所有直播"}
    except Exception as e:
        logger.error(f"停止所有直播错误: {e}")
        raise HTTPException(status_code=500, detail=str(e))
