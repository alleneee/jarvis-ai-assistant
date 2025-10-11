"""FastAPI 应用主入口."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1 import chat, voice
from app.config import Settings, get_settings
from app.core.middleware import (
    ExceptionHandlerMiddleware,
    LoggingMiddleware,
    RequestIDMiddleware,
)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """应用生命周期管理."""
    settings = get_settings()

    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Default model: {settings.default_model}")

    yield

    logger.info(f"Shutting down {settings.app_name}")


def _configure_cors(app: FastAPI, settings: Settings) -> None:
    """配置 CORS 中间件."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_credentials,
        allow_methods=settings.cors_methods,
        allow_headers=settings.cors_headers,
    )


def _register_routes(app: FastAPI, settings: Settings) -> None:
    """注册路由."""
    app.include_router(chat.router, prefix="/api/v1")
    app.include_router(voice.router, prefix="/api/v1")

    @app.get("/health", tags=["health"])
    async def health_check() -> JSONResponse:
        """健康检查端点."""
        return JSONResponse(
            content={
                "status": "healthy",
                "app": settings.app_name,
                "version": settings.app_version,
                "environment": settings.environment,
            }
        )

    @app.get("/", tags=["root"])
    async def root() -> JSONResponse:
        """根路径."""
        return JSONResponse(
            content={
                "message": f"Welcome to {settings.app_name} API",
                "version": settings.app_version,
                "docs": "/docs",
                "health": "/health",
            }
        )


def create_app() -> FastAPI:
    """创建 FastAPI 应用."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI 助手 API 服务，基于 FastAPI、LiteLLM 和 Agno",
        lifespan=lifespan,
        debug=settings.debug,
    )

    _configure_cors(app, settings)
    # 注意中间件注册顺序：后注册的先执行
    # 执行顺序: RequestID -> Logging -> ExceptionHandler -> 路由处理
    app.add_middleware(ExceptionHandlerMiddleware)
    app.add_middleware(LoggingMiddleware)
    app.add_middleware(RequestIDMiddleware)
    _register_routes(app, settings)

    return app


# 创建应用实例
app = create_app()

if __name__ == "__main__":
    import uvicorn

    settings = get_settings()

    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower(),
    )
