"""
语音模块协议定义 (用于类型提示).

使用 typing.Protocol 而非抽象基类 (ABC) 实现结构化子类型.
"""

from collections.abc import AsyncIterator
from typing import Protocol


class ASRProtocol(Protocol):
    """ASR (自动语音识别) 协议."""

    async def initialize(self) -> None:
        """初始化 ASR 模型."""
        ...

    async def transcribe(
        self,
        audio_data: bytes,
        language: str | None = None,
        **kwargs,
    ) -> str:
        """将音频转录为文本."""
        ...

    async def transcribe_stream(
        self,
        audio_stream: AsyncIterator[bytes],
        language: str | None = None,
        **kwargs,
    ) -> str:
        """将流式音频转录为文本."""
        ...

    async def cleanup(self) -> None:
        """清理资源."""
        ...

    @property
    def is_ready(self) -> bool:
        """检查模型是否就绪."""
        ...

    @property
    def supported_languages(self) -> list[str]:
        """获取支持的语言列表."""
        ...


class VADProtocol(Protocol):
    """VAD (语音活动检测) 协议."""

    async def initialize(self) -> None:
        """初始化 VAD 模型."""
        ...

    async def detect_speech(self, audio_data: bytes) -> bool:
        """检测音频中是否包含语音."""
        ...

    async def get_speech_timestamps(self, audio_data: bytes) -> list[tuple[float, float]]:
        """获取语音片段的时间戳."""
        ...

    async def cleanup(self) -> None:
        """清理资源."""
        ...

    @property
    def is_ready(self) -> bool:
        """检查模型是否就绪."""
        ...


class TTSProtocol(Protocol):
    """TTS (文本转语音) 协议."""

    async def initialize(self) -> None:
        """初始化 TTS 引擎."""
        ...

    async def synthesize(
        self,
        text: str,
        voice: str | None = None,
        **kwargs,
    ) -> bytes:
        """将文本合成为语音音频."""
        ...

    async def synthesize_stream(
        self,
        text: str,
        voice: str | None = None,
        **kwargs,
    ) -> AsyncIterator[bytes]:
        """将文本合成为流式语音音频."""
        ...

    async def list_voices(self) -> list[dict]:
        """列出可用的语音."""
        ...

    async def cleanup(self) -> None:
        """清理资源."""
        ...

    @property
    def is_ready(self) -> bool:
        """检查引擎是否就绪."""
        ...
