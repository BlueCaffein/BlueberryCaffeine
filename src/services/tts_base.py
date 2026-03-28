from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from pydantic import BaseModel


class SynthesisResult(BaseModel):
    audio_data: bytes
    content_type: str = "audio/mpeg"
    duration: Optional[float] = None


class BaseTTSService(ABC):
    @abstractmethod
    async def synthesize(
        self,
        text: str,
        voice: Optional[str] = None,
    ) -> SynthesisResult:
        pass

    @abstractmethod
    async def synthesize_to_file(
        self,
        text: str,
        output_path: str | Path,
        voice: Optional[str] = None,
    ) -> Path:
        pass
