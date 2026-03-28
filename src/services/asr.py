from pathlib import Path
from typing import Optional

from openai import AsyncOpenAI
from loguru import logger

from src.core.config import config
from src.services.asr_base import BaseASRService, TranscriptionResult


class OpenAIASRService(BaseASRService):
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=config.llm.api_key,
            base_url=config.llm.base_url,
        )
        self.model = config.asr.model
        self.default_language = config.asr.language

    async def transcribe(
        self,
        audio_data: bytes,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        import io
        
        audio_file = io.BytesIO(audio_data)
        audio_file.name = "audio.webm"
        
        response = await self.client.audio.transcriptions.create(
            model=self.model,
            file=audio_file,
            language=language or self.default_language,
        )
        
        return TranscriptionResult(
            text=response.text,
            language=language or self.default_language,
        )

    async def transcribe_file(
        self,
        file_path: str | Path,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        path = Path(file_path)
        
        with open(path, "rb") as audio_file:
            response = await self.client.audio.transcriptions.create(
                model=self.model,
                file=audio_file,
                language=language or self.default_language,
            )
        
        return TranscriptionResult(
            text=response.text,
            language=language or self.default_language,
        )


class MockASRService(BaseASRService):
    async def transcribe(
        self,
        audio_data: bytes,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        return TranscriptionResult(
            text="这是一段模拟的语音识别结果",
            language=language or "zh",
        )

    async def transcribe_file(
        self,
        file_path: str | Path,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        return TranscriptionResult(
            text="这是一段模拟的语音识别结果",
            language=language or "zh",
        )


def get_asr_service() -> BaseASRService:
    provider = config.asr.provider.lower()
    
    if provider == "openai":
        if not config.llm.api_key:
            logger.warning("未配置OpenAI API Key，使用Mock ASR服务")
            return MockASRService()
        return OpenAIASRService()
    else:
        logger.warning(f"未知的ASR提供商: {provider}，使用Mock服务")
        return MockASRService()


asr_service = get_asr_service()
