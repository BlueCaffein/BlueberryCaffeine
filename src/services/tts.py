from pathlib import Path
from typing import Optional

from openai import AsyncOpenAI
from loguru import logger

from src.core.config import config
from src.services.tts_base import BaseTTSService, SynthesisResult


class OpenAITTSService(BaseTTSService):
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=config.llm.api_key,
            base_url=config.llm.base_url,
        )
        self.model = config.tts.model
        self.default_voice = config.tts.voice
        self.speed = config.tts.speed

    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
    ) -> SynthesisResult:
        response = await self.client.audio.speech.create(
            model=self.model,
            voice=voice or self.default_voice,
            input=text,
            speed=self.speed,
        )
        
        audio_data = response.content
        
        return SynthesisResult(
            audio_data=audio_data,
            content_type="audio/mpeg",
        )

    async def synthesize_to_file(
        self,
        text: str,
        output_path: str | Path,
        voice: Optional[str] = None,
    ) -> Path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        response = await self.client.audio.speech.create(
            model=self.model,
            voice=voice or self.default_voice,
            input=text,
            speed=self.speed,
        )
        
        response.stream_to_file(str(path))
        
        return path


class MockTTSService(BaseTTSService):
    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
    ) -> SynthesisResult:
        mock_audio = b"MOCK_AUDIO_DATA_" + text.encode()[:100]
        
        return SynthesisResult(
            audio_data=mock_audio,
            content_type="audio/mpeg",
        )

    async def synthesize_to_file(
        self,
        text: str,
        output_path: str | Path,
        voice: Optional[str] = None,
    ) -> Path:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        mock_audio = b"MOCK_AUDIO_DATA_" + text.encode()[:100]
        path.write_bytes(mock_audio)
        
        return path


def get_tts_service() -> BaseTTSService:
    provider = config.tts.provider.lower()
    
    if provider == "openai":
        if not config.llm.api_key:
            logger.warning("未配置OpenAI API Key，使用Mock TTS服务")
            return MockTTSService()
        return OpenAITTSService()
    else:
        logger.warning(f"未知的TTS提供商: {provider}，使用Mock服务")
        return MockTTSService()


tts_service = get_tts_service()
