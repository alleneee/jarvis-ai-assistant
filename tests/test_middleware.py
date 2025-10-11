"""测试异常处理中间件."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.exceptions import (
    LLMAPIError,
    LLMRateLimitError,
    LLMTimeoutError,
)
from app.core.middleware import ExceptionHandlerMiddleware


def create_test_app() -> FastAPI:
    """创建测试应用."""
    app = FastAPI()
    app.add_middleware(ExceptionHandlerMiddleware)

    @app.get("/rate-limit")
    async def trigger_rate_limit():
        raise LLMRateLimitError("API rate limit exceeded", retry_after=60)

    @app.get("/api-error")
    async def trigger_api_error():
        raise LLMAPIError(
            "API request failed",
            status_code=503,
            provider="deepseek",
            details={"error_code": "service_unavailable"},
        )

    @app.get("/timeout")
    async def trigger_timeout():
        raise LLMTimeoutError("Request timeout after 30s")

    @app.get("/unexpected")
    async def trigger_unexpected():
        raise ValueError("Unexpected error")

    return app


@pytest.fixture
def client():
    """创建测试客户端."""
    app = create_test_app()
    return TestClient(app)


def test_rate_limit_error(client):
    """测试速率限制错误处理."""
    response = client.get("/rate-limit")

    assert response.status_code == 429
    data = response.json()
    assert data["error"] == "RateLimitError"
    assert "rate limit exceeded" in data["message"].lower()
    assert data["retry_after"] == 60
    assert "request_id" in data


def test_api_error(client):
    """测试 API 错误处理."""
    response = client.get("/api-error")

    assert response.status_code == 503
    data = response.json()
    assert data["error"] == "LLMAPIError"
    assert "API request failed" in data["message"]
    assert data["provider"] == "deepseek"
    assert "request_id" in data


def test_timeout_error(client):
    """测试超时错误处理."""
    response = client.get("/timeout")

    assert response.status_code == 504
    data = response.json()
    assert data["error"] == "TimeoutError"
    assert "timeout" in data["message"].lower()
    assert "request_id" in data


def test_unexpected_error(client):
    """测试未预期异常处理."""
    response = client.get("/unexpected")

    assert response.status_code == 500
    data = response.json()
    assert data["error"] == "InternalServerError"
    assert data["message"] == "服务器内部错误"
    assert "request_id" in data
