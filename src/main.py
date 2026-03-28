import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from src.core.config import config
from src.api.routes import router as api_router
from src.api.websocket import websocket_handler
from src.services.live import live_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("AI虚拟主播服务启动中...")
    
    for platform_config in config.live.platforms:
        if platform_config.enabled and platform_config.room_id:
            await live_manager.add_platform(
                platform_config.name,
                platform_config.room_id,
                use_mock=True,
            )
    
    await live_manager.start_all()
    
    logger.info(f"服务已启动: http://{config.server.host}:{config.server.port}")
    logger.info(f"API文档: http://{config.server.host}:{config.server.port}/docs")
    
    yield
    
    logger.info("AI虚拟主播服务关闭中...")
    await live_manager.stop_all()
    logger.info("服务已关闭")


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI虚拟主播后端",
        description="支持语音交互、大模型对话、直播弹幕互动的AI虚拟主播后端服务",
        version="0.1.0",
        lifespan=lifespan,
    )
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    app.include_router(api_router, prefix="/api/v1")
    
    @app.get("/")
    async def root():
        return {
            "name": "AI虚拟主播后端",
            "version": "0.1.0",
            "status": "running",
            "character": config.character.name,
            "docs": "/docs",
        }
    
    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}
    
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        await websocket_handler(websocket)
    
    @app.exception_handler(Exception)
    async def global_exception_handler(request, exc):
        logger.error(f"全局异常: {exc}")
        return JSONResponse(
            status_code=500,
            content={"detail": str(exc)},
        )
    
    return app


app = create_app()


def main():
    import uvicorn
    
    uvicorn.run(
        "src.main:app",
        host=config.server.host,
        port=config.server.port,
        reload=config.server.debug,
        log_level="debug" if config.server.debug else "info",
    )


if __name__ == "__main__":
    main()
