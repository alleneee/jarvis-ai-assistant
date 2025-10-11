"""聊天 API 路由."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse

from app.agents.chat_agent import ChatAgent
from app.api.deps import get_chat_agent
from app.schemas.chat import ChatRequest, ChatResponse, ErrorResponse, StreamChunk

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post(
    "",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    responses={
        400: {"model": ErrorResponse, "description": "请求参数错误"},
        401: {"model": ErrorResponse, "description": "认证失败"},
        429: {"model": ErrorResponse, "description": "速率限制"},
        500: {"model": ErrorResponse, "description": "服务器内部错误"},
        503: {"model": ErrorResponse, "description": "服务不可用"},
    },
)
async def chat(
    request: ChatRequest,
    agent: Annotated[ChatAgent, Depends(get_chat_agent)],
) -> ChatResponse | StreamingResponse:
    """
    聊天接口.

    支持同步和流式两种响应模式：
    - 同步模式 (stream=false): 返回完整的 JSON 响应
    - 流式模式 (stream=true): 返回 SSE 流式响应

    Args:
        request: 聊天请求
        agent: 聊天 Agent（依赖注入）

    Returns:
        ChatResponse 或 StreamingResponse
    """
    logger.info(f"Received chat request: stream={request.stream}")

    if request.stream:
        return await _handle_stream_chat(request, agent)
    return await _handle_sync_chat(request, agent)


async def _handle_sync_chat(request: ChatRequest, agent: ChatAgent) -> ChatResponse:
    """处理同步聊天请求."""
    response, model_used, usage = await agent.execute(
        user_message=request.message,
        model=request.model,
        stream=False,
        temperature=request.temperature,
        max_tokens=request.max_tokens,
        session_id=request.session_id,
        conversation_history=request.conversation_history,
    )

    return ChatResponse(
        response=response,
        model_used=model_used,
        usage=usage,
        finish_reason="stop",
    )


async def _handle_stream_chat(request: ChatRequest, agent: ChatAgent) -> StreamingResponse:
    """处理流式聊天请求."""

    async def stream_generator():
        """SSE 流式生成器."""
        try:
            stream_iterator = await agent.execute(
                user_message=request.message,
                model=request.model,
                stream=True,
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                session_id=request.session_id,
                conversation_history=request.conversation_history,
            )

            async for chunk in stream_iterator:
                chunk_data = chunk.model_dump_json()
                yield f"data: {chunk_data}\n\n"

            yield "data: [DONE]\n\n"

        except Exception as e:
            logger.error(f"Stream error: {e}")
            error_chunk = StreamChunk(
                content=f"[ERROR: {str(e)}]",
                finish_reason="error",
                model_used=request.model or "unknown",
            )
            yield f"data: {error_chunk.model_dump_json()}\n\n"

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
