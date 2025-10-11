"""
Voice API routes.

RESTful and WebSocket endpoints for voice processing.
"""

import base64
import logging
import time

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status

from app.api.deps import get_chat_agent
from app.voice.exceptions import VoiceException
from app.schemas.voice import (
    SynthesizeRequest,
    SynthesizeResponse,
    TranscribeRequest,
    TranscribeResponse,
    VADRequest,
    VADResponse,
    VoiceConversationRequest,
    VoiceConversationResponse,
    VoiceInfoResponse,
)
from app.voice.deps import get_voice_manager
from app.voice.manager import VoiceManager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/voice", tags=["voice"])


@router.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    request: TranscribeRequest,
    voice_manager: VoiceManager = Depends(get_voice_manager),
):
    """
    转录音频为文本。

    将音频数据通过 ASR 转换为文字,支持多语言和 VAD 过滤。
    """
    if not voice_manager.has_asr:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ASR service not available",
        )

    try:
        # Decode base64 audio
        audio_data = base64.b64decode(request.audio_base64)

        # Initialize if needed
        if not voice_manager.is_initialized:
            await voice_manager.initialize()

        # Transcribe with timing
        start_time = time.time()

        text = await voice_manager.process_voice_input(
            audio_data=audio_data,
            language=request.language,
            use_vad=request.use_vad,
        )

        duration_ms = (time.time() - start_time) * 1000

        return TranscribeResponse(
            text=text or "",
            detected_language=request.language,
            duration_ms=duration_ms,
        )

    except VoiceException as e:
        logger.error(f"Transcription failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/synthesize", response_model=SynthesizeResponse)
async def synthesize_speech(
    request: SynthesizeRequest,
    voice_manager: VoiceManager = Depends(get_voice_manager),
):
    """
    将文本合成为语音。

    使用 TTS 将文字转换为自然的语音,支持多种语音和语言。
    """
    if not voice_manager.has_tts:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TTS service not available",
        )

    try:
        # Initialize if needed
        if not voice_manager.is_initialized:
            await voice_manager.initialize()

        # Synthesize with timing
        start_time = time.time()

        audio_data = await voice_manager.synthesize_speech(
            text=request.text,
            voice=request.voice,
            rate=request.rate,
            volume=request.volume,
            pitch=request.pitch,
        )

        duration_ms = (time.time() - start_time) * 1000

        # Encode audio to base64
        audio_base64 = base64.b64encode(audio_data).decode("utf-8")

        return SynthesizeResponse(
            audio_base64=audio_base64,
            duration_ms=duration_ms,
        )

    except VoiceException as e:
        logger.error(f"Synthesis failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/conversation", response_model=VoiceConversationResponse)
async def voice_conversation(
    request: VoiceConversationRequest,
    chat_agent=Depends(get_chat_agent),
):
    """
    灵活的对话流程，支持多种输入输出组合。

    支持的模式:
    - 语音输入 → 文本输出 (ASR only)
    - 语音输入 → 语音输出 (完整语音对话)

    注意: 对于纯文本对话，请使用 /api/v1/chat 端点。
    """
    try:
        # Decode audio (required for this endpoint)
        audio_data = base64.b64decode(request.audio_base64)

        # Process with timing
        start_time = time.time()

        # Use the flexible voice_chat method
        result = await chat_agent.voice_chat(
            message=audio_data,  # Pass as bytes for audio input
            language=request.language,
            use_vad=request.use_vad,
            synthesize_response=request.synthesize_response,
            voice=request.voice,
        )

        duration_ms = (time.time() - start_time) * 1000

        # Encode audio response if present
        audio_base64 = None
        if "assistant_audio" in result:
            audio_base64 = base64.b64encode(result["assistant_audio"]).decode("utf-8")

        return VoiceConversationResponse(
            user_message=result["user_text"],
            assistant_message=result["assistant_text"],
            audio_base64=audio_base64,
            duration_ms=duration_ms,
        )

    except Exception as e:
        logger.error(f"Voice conversation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.post("/vad", response_model=VADResponse)
async def detect_voice_activity(
    request: VADRequest,
    voice_manager: VoiceManager = Depends(get_voice_manager),
):
    """
    语音活动检测。

    检测音频中是否包含语音,并返回语音片段边界。
    """
    if not voice_manager.has_vad:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="VAD service not available",
        )

    try:
        # Decode audio
        audio_data = base64.b64decode(request.audio_base64)

        # Initialize if needed
        if not voice_manager.is_initialized:
            await voice_manager.initialize()

        # Detect speech
        has_speech = await voice_manager.detect_speech(
            audio_chunk=audio_data,
            sample_rate=request.sample_rate,
        )

        return VADResponse(
            has_speech=has_speech,
            confidence=None,  # Can add confidence score if VAD provides it
            segments=None,  # Can add segment detection
        )

    except VoiceException as e:
        logger.error(f"VAD failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get("/info", response_model=VoiceInfoResponse)
async def get_voice_info(
    voice_manager: VoiceManager = Depends(get_voice_manager),
):
    """
    获取语音功能信息。

    返回当前可用的语音功能、支持的语言和可用的语音列表。
    """
    # Initialize if needed to get accurate info
    if not voice_manager.is_initialized:
        try:
            await voice_manager.initialize()
        except Exception as e:
            logger.warning(f"Failed to initialize for info: {e}")

    supported_langs = []
    if voice_manager.asr:
        supported_langs = voice_manager.asr.supported_languages

    available_voices = []
    default_voice = None
    if voice_manager.tts:
        available_voices = voice_manager.tts.available_voices
        default_voice = voice_manager.tts.default_voice

    return VoiceInfoResponse(
        asr_enabled=voice_manager.has_asr,
        vad_enabled=voice_manager.has_vad,
        tts_enabled=voice_manager.has_tts,
        supported_languages=supported_langs,
        available_voices=available_voices,
        default_voice=default_voice,
    )


@router.websocket("/ws")
async def websocket_voice_chat(
    websocket: WebSocket,
    user_id: str | None = None,
):
    """
    WebSocket 语音对话。

    支持实时双向语音通信,客户端发送音频,服务器返回文本和音频响应。

    协议:
    - 接收: 二进制音频数据 (16-bit PCM, mono, 16kHz)
    - 发送: JSON 消息 {"type": "text|audio", "data": "..."}
    """
    await websocket.accept()
    logger.info(f"WebSocket connection established for user: {user_id}")

    chat_agent = await get_chat_agent()

    if not chat_agent.voice_enabled:
        await websocket.send_json(
            {
                "type": "error",
                "data": "Voice functionality not available",
            }
        )
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        return

    try:
        # Message loop
        while True:
            # Receive audio data
            audio_data = await websocket.receive_bytes()

            # Process voice message using flexible voice_chat
            result = await chat_agent.voice_chat(
                message=audio_data,  # Pass as bytes for audio input
                use_vad=True,
                synthesize_response=True,
            )

            # Send transcribed text
            await websocket.send_json(
                {
                    "type": "user_text",
                    "data": result["user_text"],
                }
            )

            # Send assistant text response
            await websocket.send_json(
                {
                    "type": "assistant_text",
                    "data": result["assistant_text"],
                }
            )

            # Send audio response if available
            if "assistant_audio" in result:
                audio_base64 = base64.b64encode(result["assistant_audio"]).decode("utf-8")
                await websocket.send_json(
                    {
                        "type": "assistant_audio",
                        "data": audio_base64,
                    }
                )

    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for user: {user_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
