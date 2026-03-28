from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional

from pydantic import BaseModel


class TranscriptionResult(BaseModel):
    text: str
    language: Optional[str] = None
    duration: Optional[float] = None


class BaseASRService(ABC):
    @abstractmethod
    async def transcribe(
        self,
        audio_data: bytes,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        pass

    @abstractmethod
    async def transcribe_file(
        self,
        file_path: str | Path,
        language: Optional[str] = None,
    ) -> TranscriptionResult:
        pass
