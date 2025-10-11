"""
语音管理器.

集中管理并协调 ASR、VAD 和 TTS 组件.
遵循单一职责和依赖倒置原则.
"""

import logging
from collections.abc import AsyncIterator
from pathlib import Path

from app.voice.exceptions import VoiceException
from app.voice.protocols import ASRProtocol, TTSProtocol, VADProtocol

logger = logging.getLogger(__name__)


class VoiceManager:
    """
    语音处理组件的统一管理器.

    协调 ASR、VAD 和 TTS 组件的生命周期管理.
    为语音应用提供高层 API.
    """

    def __init__(
        self,
        asr: ASRProtocol | None = None,
        vad: VADProtocol | None = None,
        tts: TTSProtocol | None = None,
    ):
        """
        初始化语音管理器.

        Args:
            asr: ASR 实现 (可选)
            vad: VAD 实现 (可选)
            tts: TTS 实现 (可选)
        """
        self.asr = asr
        self.vad = vad
        self.tts = tts

        self._initialized = False

    async def initialize(self) -> None:
        """
        初始化所有语音组件.

        Raises:
            VoiceException: 如果任何组件初始化失败
        """
        try:
            logger.info("正在初始化语音管理器组件")

            # 初始化 ASR
            if self.asr:
                await self.asr.initialize()
                logger.info("ASR 已初始化")

            # 初始化 VAD
            if self.vad:
                await self.vad.initialize()
                logger.info("VAD 已初始化")

            # 初始化 TTS
            if self.tts:
                await self.tts.initialize()
                logger.info("TTS 已初始化")

            self._initialized = True
            logger.info("语音管理器已完全初始化")

        except Exception as e:
            await self.cleanup()  # 清理任何部分初始化的组件
            raise VoiceException(f"语音管理器初始化失败: {e}") from e

    async def cleanup(self) -> None:
        """清理所有语音组件."""
        logger.info("正在清理语音管理器")

        if self.asr:
            try:
                await self.asr.cleanup()
            except Exception as e:
                logger.error(f"ASR 清理错误: {e}")

        if self.vad:
            try:
                await self.vad.cleanup()
            except Exception as e:
                logger.error(f"VAD 清理错误: {e}")

        if self.tts:
            try:
                await self.tts.cleanup()
            except Exception as e:
                logger.error(f"TTS 清理错误: {e}")

        self._initialized = False
        logger.info("语音管理器已清理")

    async def transcribe_audio(
        self,
        audio_data: bytes | Path,
        language: str | None = None,
        **kwargs,
    ) -> str:
        """
        使用 ASR 将音频转录为文本.

        Args:
            audio_data: 音频字节或文件路径
            language: 语言代码 (可选, 如为 None 则自动检测)
            **kwargs: 额外的 ASR 参数

        Returns:
            转录的文本

        Raises:
            VoiceException: 如果 ASR 不可用或转录失败
        """
        if not self.asr:
            raise VoiceException("ASR 组件未配置")

        if not self._initialized:
            raise VoiceException("语音管理器未初始化")

        return await self.asr.transcribe(audio_data, language, **kwargs)

    async def detect_speech(
        self,
        audio_chunk: bytes,
        sample_rate: int = 16000,
        **kwargs,
    ) -> bool:
        """
        使用 VAD 检测音频块中是否包含语音.

        Args:
            audio_chunk: 音频数据字节
            sample_rate: 采样率 (Hz)
            **kwargs: 额外的 VAD 参数

        Returns:
            如果检测到语音则返回 True

        Raises:
            VoiceException: 如果 VAD 不可用或检测失败
        """
        if not self.vad:
            raise VoiceException("VAD 组件未配置")

        if not self._initialized:
            raise VoiceException("语音管理器未初始化")

        return await self.vad.is_speech(audio_chunk, sample_rate, **kwargs)

    async def synthesize_speech(
        self,
        text: str,
        output_path: Path | None = None,
        voice: str | None = None,
        **kwargs,
    ) -> bytes | Path:
        """
        使用 TTS 将文本合成为语音.

        Args:
            text: 要合成的文本
            output_path: 可选的音频文件保存路径
            voice: 语音标识符 (可选)
            **kwargs: 额外的 TTS 参数

        Returns:
            如果 output_path 为 None 则返回音频字节, 否则返回路径

        Raises:
            VoiceException: 如果 TTS 不可用或合成失败
        """
        if not self.tts:
            raise VoiceException("TTS 组件未配置")

        if not self._initialized:
            raise VoiceException("语音管理器未初始化")

        return await self.tts.synthesize(text, output_path, voice, **kwargs)

    async def synthesize_speech_stream(
        self,
        text: str,
        voice: str | None = None,
        **kwargs,
    ) -> AsyncIterator[bytes]:
        """
        将文本合成为流式音频.

        Args:
            text: 要合成的文本
            voice: 语音标识符 (可选)
            **kwargs: 额外的 TTS 参数

        Yields:
            音频块字节

        Raises:
            VoiceException: 如果 TTS 不可用或合成失败
        """
        if not self.tts:
            raise VoiceException("TTS 组件未配置")

        if not self._initialized:
            raise VoiceException("语音管理器未初始化")

        async for chunk in self.tts.synthesize_stream(text, voice, **kwargs):
            yield chunk

    async def process_voice_input(
        self,
        audio_data: bytes,
        language: str | None = None,
        use_vad: bool = True,
    ) -> str | None:
        """
        处理语音输入: VAD + ASR 流水线.

        Args:
            audio_data: 音频数据字节
            language: ASR 语言
            use_vad: 是否应用 VAD 过滤

        Returns:
            如果检测到语音则返回转录文本, 否则返回 None

        Raises:
            VoiceException: 如果处理失败
        """
        if not self.asr:
            raise VoiceException("语音输入处理需要 ASR 组件")

        # 可选的 VAD 过滤
        if use_vad and self.vad:
            has_speech = await self.detect_speech(audio_data)
            if not has_speech:
                logger.debug("音频中未检测到语音")
                return None

        # 转录音频
        text = await self.transcribe_audio(audio_data, language)
        return text if text.strip() else None

    async def generate_voice_response(
        self,
        text: str,
        voice: str | None = None,
        stream: bool = False,
    ) -> bytes | AsyncIterator[bytes]:
        """
        从文本生成语音响应.

        Args:
            text: 响应文本
            voice: 语音标识符
            stream: 是否流式传输音频

        Returns:
            音频字节或异步块迭代器

        Raises:
            VoiceException: 如果 TTS 失败
        """
        if not self.tts:
            raise VoiceException("语音响应生成需要 TTS 组件")

        if stream:
            return self.synthesize_speech_stream(text, voice)
        else:
            return await self.synthesize_speech(text, voice=voice)

    @property
    def is_initialized(self) -> bool:
        """检查管理器是否已初始化."""
        return self._initialized

    @property
    def has_asr(self) -> bool:
        """检查 ASR 是否可用."""
        return self.asr is not None and (not self._initialized or self.asr.is_ready)

    @property
    def has_vad(self) -> bool:
        """检查 VAD 是否可用."""
        return self.vad is not None and (not self._initialized or self.vad.is_ready)

    @property
    def has_tts(self) -> bool:
        """检查 TTS 是否可用."""
        return self.tts is not None and (not self._initialized or self.tts.is_ready)

    async def __aenter__(self):
        """异步上下文管理器入口."""
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口."""
        await self.cleanup()
