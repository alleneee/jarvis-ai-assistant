"""中间件模块."""

import logging
import time
import uuid
from collections.abc import Callable

from fastapi import Request, Response, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.exceptions import (
    AgentError,
    JarvisBaseException,
    LLMAPIError,
    LLMRateLimitError,
    LLMServiceError,
    LLMTimeoutError,
)

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """请求 ID 中间件,为每个请求生成唯一标识."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求并添加 Request ID."""
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id

        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id

        return response


class LoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """记录请求和响应信息."""
        request_id = getattr(request.state, "request_id", "unknown")
        start_time = time.time()

        logger.info(
            "Request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "client": request.client.host if request.client else None,
            },
        )

        try:
            response = await call_next(request)
            process_time = time.time() - start_time

            logger.info(
                "Request completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "process_time": f"{process_time:.3f}s",
                },
            )

            response.headers["X-Process-Time"] = str(process_time)
            return response

        except Exception as e:
            process_time = time.time() - start_time
            logger.error(
                "Request failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                    "error": str(e),
                    "process_time": f"{process_time:.3f}s",
                },
                exc_info=True,
            )
            raise


class ExceptionHandlerMiddleware(BaseHTTPMiddleware):
    """异常处理中间件,统一处理业务异常."""

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """捕获并处理异常."""
        try:
            return await call_next(request)
        except Exception as e:
            return self._handle_exception(e, request)

    def _handle_exception(self, exc: Exception, request: Request) -> JSONResponse:
        """将异常转换为统一的 JSON 响应."""
        request_id = getattr(request.state, "request_id", "unknown")

        # LLM 速率限制错误
        if isinstance(exc, LLMRateLimitError):
            logger.warning(f"Rate limit error: {exc}", extra={"request_id": request_id})
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "error": "RateLimitError",
                    "message": str(exc),
                    "request_id": request_id,
                    "retry_after": exc.retry_after,
                },
                headers={"Retry-After": str(exc.retry_after)} if exc.retry_after else {},
            )

        # LLM API 错误
        if isinstance(exc, LLMAPIError):
            logger.error(f"API error: {exc}", extra={"request_id": request_id})
            return JSONResponse(
                status_code=exc.status_code or status.HTTP_503_SERVICE_UNAVAILABLE,
                content={
                    "error": "LLMAPIError",
                    "message": str(exc),
                    "request_id": request_id,
                    "provider": exc.provider,
                    "details": exc.details,
                },
            )

        # LLM 超时错误
        if isinstance(exc, LLMTimeoutError):
            logger.error(f"Timeout error: {exc}", extra={"request_id": request_id})
            return JSONResponse(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                content={
                    "error": "TimeoutError",
                    "message": str(exc),
                    "request_id": request_id,
                },
            )

        # LLM 服务错误和 Agent 错误
        if isinstance(exc, (LLMServiceError, AgentError)):
            logger.error(f"Service error: {exc}", extra={"request_id": request_id})
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": type(exc).__name__,
                    "message": str(exc),
                    "request_id": request_id,
                    "details": exc.details if isinstance(exc, JarvisBaseException) else None,
                },
            )

        # 其他自定义异常
        if isinstance(exc, JarvisBaseException):
            logger.error(f"Application error: {exc}", extra={"request_id": request_id})
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "error": type(exc).__name__,
                    "message": str(exc),
                    "request_id": request_id,
                    "details": exc.details,
                },
            )

        # 未预期的异常
        logger.exception(f"Unexpected error: {exc}", extra={"request_id": request_id})
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "InternalServerError",
                "message": "服务器内部错误",
                "request_id": request_id,
            },
        )
