from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Callable, Optional, Awaitable


class MessageType(Enum):
    DANMU = "danmu"
    GIFT = "gift"
    ENTER = "enter"
    FOLLOW = "follow"
    LIKE = "like"
    SUPER_CHAT = "super_chat"


@dataclass
class LiveMessage:
    platform: str
    room_id: str
    user_id: str
    username: str
    content: str
    message_type: MessageType
    timestamp: datetime
    extra: Optional[dict] = None
    
    def to_dict(self) -> dict:
        return {
            "platform": self.platform,
            "room_id": self.room_id,
            "user_id": self.user_id,
            "username": self.username,
            "content": self.content,
            "message_type": self.message_type.value,
            "timestamp": self.timestamp.isoformat(),
            "extra": self.extra,
        }


MessageHandler = Callable[[LiveMessage], Awaitable[None]]


class BaseLiveService(ABC):
    def __init__(self, room_id: str):
        self.room_id = room_id
        self.handlers: list[MessageHandler] = []
        self._running = False

    def add_handler(self, handler: MessageHandler):
        self.handlers.append(handler)

    def remove_handler(self, handler: MessageHandler):
        if handler in self.handlers:
            self.handlers.remove(handler)

    async def _dispatch(self, message: LiveMessage):
        for handler in self.handlers:
            try:
                await handler(message)
            except Exception as e:
                from loguru import logger
                logger.error(f"弹幕处理器错误: {e}")

    @abstractmethod
    async def connect(self):
        pass

    @abstractmethod
    async def disconnect(self):
        pass

    @abstractmethod
    async def start(self):
        pass

    @abstractmethod
    async def stop(self):
        pass

    @property
    def is_running(self) -> bool:
        return self._running
