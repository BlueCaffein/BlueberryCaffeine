from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional

from pydantic import BaseModel


class Message(BaseModel):
    role: str
    content: str


class ChatResponse(BaseModel):
    content: str
    finish_reason: str = "stop"


class BaseLLMService(ABC):
    @abstractmethod
    async def chat(
        self,
        messages: list[Message],
        stream: bool = False,
    ) -> ChatResponse | AsyncIterator[str]:
        pass

    @abstractmethod
    async def chat_with_context(
        self,
        user_input: str,
        context: Optional[list[Message]] = None,
        stream: bool = False,
    ) -> ChatResponse | AsyncIterator[str]:
        pass

    @abstractmethod
    def clear_context(self):
        pass
