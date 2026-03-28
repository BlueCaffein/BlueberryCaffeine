import asyncio
import random
from datetime import datetime
from typing import Optional

from loguru import logger

from src.services.live_base import BaseLiveService, LiveMessage, MessageType


class MockLiveService(BaseLiveService):
    def __init__(self, room_id: str, platform: str = "mock"):
        super().__init__(room_id)
        self.platform = platform
        self._task: Optional[asyncio.Task] = None
        self.mock_users = [
            "小明", "小红", "小华", "小丽", "阿强",
            "小美", "大壮", "阿杰", "小芳", "老王",
        ]
        self.mock_messages = [
            "主播好可爱！",
            "今天直播多久呀？",
            "哈哈哈太好笑了",
            "支持主播！",
            "第一次来，关注了",
            "主播唱首歌吧",
            "666666",
            "主播加油！",
            "今天状态不错",
            "什么时候下播？",
            "主播今天好漂亮",
            "爱了爱了",
            "打卡打卡",
            "主播多大了？",
            "哪里人呀？",
        ]

    async def connect(self):
        logger.info(f"[{self.platform}] 连接到直播间: {self.room_id}")

    async def disconnect(self):
        logger.info(f"[{self.platform}] 断开直播间: {self.room_id}")

    async def _generate_mock_messages(self):
        await self.connect()
        self._running = True
        
        while self._running:
            try:
                user = random.choice(self.mock_users)
                content = random.choice(self.mock_messages)
                msg_type = random.choice([MessageType.DANMU, MessageType.DANMU, MessageType.DANMU, MessageType.LIKE])
                
                message = LiveMessage(
                    platform=self.platform,
                    room_id=self.room_id,
                    user_id=f"mock_{hash(user) % 10000}",
                    username=user,
                    content=content,
                    message_type=msg_type,
                    timestamp=datetime.now(),
                    extra={"mock": True},
                )
                
                await self._dispatch(message)
                
                await asyncio.sleep(random.uniform(2, 5))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"模拟弹幕生成错误: {e}")
                await asyncio.sleep(1)
        
        await self.disconnect()

    async def start(self):
        if self._running:
            return
        
        self._task = asyncio.create_task(self._generate_mock_messages())
        logger.info(f"[{self.platform}] 开始监听直播间: {self.room_id}")

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info(f"[{self.platform}] 停止监听直播间: {self.room_id}")


class BilibiliLiveService(BaseLiveService):
    BILIBILI_WS_URL = "wss://broadcastlv.chat.bilibili.com:2245/sub"
    
    def __init__(self, room_id: str):
        super().__init__(room_id)
        self._task: Optional[asyncio.Task] = None
        self._ws = None

    async def connect(self):
        logger.info(f"[Bilibili] 连接到直播间: {self.room_id}")
        try:
            import aiohttp
            self._session = aiohttp.ClientSession()
            self._ws = await self._session.ws_connect(self.BILIBILI_WS_URL)
            await self._send_heartbeat()
            await self._enter_room()
            logger.info(f"[Bilibili] 成功连接直播间: {self.room_id}")
        except Exception as e:
            logger.error(f"[Bilibili] 连接失败: {e}")
            raise

    async def _send_heartbeat(self):
        pass

    async def _enter_room(self):
        pass

    async def disconnect(self):
        if self._ws:
            await self._ws.close()
        if hasattr(self, '_session') and self._session:
            await self._session.close()
        logger.info(f"[Bilibili] 断开直播间: {self.room_id}")

    async def _listen_messages(self):
        self._running = True
        
        while self._running:
            try:
                if not self._ws:
                    await asyncio.sleep(1)
                    continue
                
                msg = await self._ws.receive()
                
                if msg.type == aiohttp.WSMsgType.TEXT:
                    pass
                elif msg.type == aiohttp.WSMsgType.BINARY:
                    await self._parse_message(msg.data)
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    logger.error(f"[Bilibili] WebSocket错误: {self._ws.exception()}")
                    break
                elif msg.type == aiohttp.WSMsgType.CLOSED:
                    logger.info("[Bilibili] WebSocket连接已关闭")
                    break
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"[Bilibili] 消息处理错误: {e}")
                await asyncio.sleep(1)
        
        await self.disconnect()

    async def _parse_message(self, data: bytes):
        try:
            message = LiveMessage(
                platform="bilibili",
                room_id=self.room_id,
                user_id="unknown",
                username="用户",
                content="弹幕内容",
                message_type=MessageType.DANMU,
                timestamp=datetime.now(),
            )
            await self._dispatch(message)
        except Exception as e:
            logger.error(f"[Bilibili] 解析消息错误: {e}")

    async def start(self):
        if self._running:
            return
        
        try:
            await self.connect()
            self._task = asyncio.create_task(self._listen_messages())
        except Exception as e:
            logger.error(f"[Bilibili] 启动失败: {e}")
            raise

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        await self.disconnect()


class LiveManager:
    def __init__(self):
        self.services: dict[str, BaseLiveService] = {}
        self._message_handlers: list = []

    def add_message_handler(self, handler):
        self._message_handlers.append(handler)

    def remove_message_handler(self, handler):
        if handler in self._message_handlers:
            self._message_handlers.remove(handler)

    async def _handle_message(self, message: LiveMessage):
        for handler in self._message_handlers:
            try:
                await handler(message)
            except Exception as e:
                logger.error(f"消息处理器错误: {e}")

    async def add_platform(self, platform: str, room_id: str, use_mock: bool = True):
        key = f"{platform}_{room_id}"
        
        if key in self.services:
            logger.warning(f"直播间已存在: {key}")
            return
        
        if use_mock or platform == "mock":
            service = MockLiveService(room_id, platform)
        elif platform == "bilibili":
            service = BilibiliLiveService(room_id)
        else:
            logger.warning(f"不支持的平台: {platform}，使用Mock服务")
            service = MockLiveService(room_id, platform)
        
        service.add_handler(self._handle_message)
        self.services[key] = service

    async def start_all(self):
        for key, service in self.services.items():
            try:
                await service.start()
            except Exception as e:
                logger.error(f"启动直播服务失败 [{key}]: {e}")

    async def stop_all(self):
        for key, service in self.services.items():
            try:
                await service.stop()
            except Exception as e:
                logger.error(f"停止直播服务失败 [{key}]: {e}")

    async def start_platform(self, platform: str, room_id: str):
        key = f"{platform}_{room_id}"
        if key in self.services:
            await self.services[key].start()

    async def stop_platform(self, platform: str, room_id: str):
        key = f"{platform}_{room_id}"
        if key in self.services:
            await self.services[key].stop()

    def get_running_platforms(self) -> list[dict]:
        return [
            {
                "platform": key.split("_")[0],
                "room_id": key.split("_")[1],
                "running": service.is_running,
            }
            for key, service in self.services.items()
        ]


live_manager = LiveManager()
