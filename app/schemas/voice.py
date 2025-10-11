"""
Voice API schemas.

Pydantic models for voice-related API requests and responses.
"""


from pydantic import BaseModel, Field


class TranscribeRequest(BaseModel):
    """Request for audio transcription."""

    audio_base64: str = Field(..., description="Base64-encoded audio data")
    language: str | None = Field(None, description="Language code (e.g., 'zh', 'en')")
    use_vad: bool = Field(True, description="Apply voice activity detection")


class TranscribeResponse(BaseModel):
    """Response from audio transcription."""

    text: str = Field(..., description="Transcribed text")
    detected_language: str | None = Field(None, description="Detected language")
    duration_ms: float | None = Field(None, description="Processing duration")


class SynthesizeRequest(BaseModel):
    """Request for speech synthesis."""

    text: str = Field(..., min_length=1, description="Text to synthesize")
    voice: str | None = Field(None, description="Voice identifier")
    language: str | None = Field(None, description="Language code")
    rate: str | None = Field(None, description="Speech rate (e.g., '+10%')")
    volume: str | None = Field(None, description="Volume (e.g., '+5%')")
    pitch: str | None = Field(None, description="Pitch (e.g., '+2Hz')")


class SynthesizeResponse(BaseModel):
    """Response from speech synthesis."""

    audio_base64: str = Field(..., description="Base64-encoded audio data")
    format: str = Field(default="audio/mp3", description="Audio format")
    duration_ms: float | None = Field(None, description="Processing duration")


class VoiceConversationRequest(BaseModel):
    """Request for voice conversation."""

    audio_base64: str = Field(..., description="Base64-encoded audio input")
    user_id: str | None = Field(None, description="User identifier for context")
    language: str | None = Field(None, description="Language code")
    use_vad: bool = Field(True, description="Apply voice activity detection")
    synthesize_response: bool = Field(True, description="Synthesize voice response")
    voice: str | None = Field(None, description="Voice for response")


class VoiceConversationResponse(BaseModel):
    """Response from voice conversation."""

    user_message: str = Field(..., description="Transcribed user message")
    assistant_message: str = Field(..., description="Assistant response text")
    audio_base64: str | None = Field(None, description="Base64-encoded audio response")
    duration_ms: float | None = Field(None, description="Total processing duration")


class VADRequest(BaseModel):
    """Request for voice activity detection."""

    audio_base64: str = Field(..., description="Base64-encoded audio data")
    sample_rate: int = Field(16000, description="Audio sample rate in Hz")


class VADResponse(BaseModel):
    """Response from voice activity detection."""

    has_speech: bool = Field(..., description="Whether speech was detected")
    confidence: float | None = Field(None, description="Detection confidence")
    segments: list[tuple[float, float]] | None = Field(
        None, description="Speech segment boundaries (start, end) in seconds"
    )


class VoiceInfoResponse(BaseModel):
    """Voice capabilities and configuration info."""

    asr_enabled: bool = Field(..., description="ASR functionality available")
    vad_enabled: bool = Field(..., description="VAD functionality available")
    tts_enabled: bool = Field(..., description="TTS functionality available")
    supported_languages: list[str] = Field(..., description="Supported language codes")
    available_voices: list[str] = Field(..., description="Available TTS voices")
    default_voice: str | None = Field(None, description="Default TTS voice")
