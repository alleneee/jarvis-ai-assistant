"""VoiceManager 单元测试."""

from unittest.mock import AsyncMock

import pytest

from app.voice.exceptions import VoiceException
from app.voice.manager import VoiceManager


@pytest.fixture
def mock_asr():
    """创建 Mock ASR."""
    asr = AsyncMock()
    asr.transcribe = AsyncMock(return_value="你好世界")
    asr.supported_languages = ["zh", "en"]
    return asr


@pytest.fixture
def mock_vad():
    """创建 Mock VAD."""
    vad = AsyncMock()
    vad.is_speech = AsyncMock(return_value=True)
    vad.threshold = 0.5
    return vad


@pytest.fixture
def mock_tts():
    """创建 Mock TTS."""
    tts = AsyncMock()
    tts.synthesize = AsyncMock(return_value=b"fake_audio_data")
    tts.available_voices = ["zh-CN-XiaoxiaoNeural"]
    tts.default_voice = "zh-CN-XiaoxiaoNeural"
    return tts


@pytest.fixture
def voice_manager(mock_asr, mock_vad, mock_tts):
    """创建 VoiceManager 实例."""
    return VoiceManager(asr=mock_asr, vad=mock_vad, tts=mock_tts)


class TestVoiceManager:
    """VoiceManager 测试类."""

    async def test_initialize(self, voice_manager, mock_asr, mock_vad, mock_tts):
        """测试初始化."""
        await voice_manager.initialize()

        mock_asr.initialize.assert_called_once()
        mock_vad.initialize.assert_called_once()
        mock_tts.initialize.assert_called_once()
        assert voice_manager.is_initialized

    async def test_cleanup(self, voice_manager, mock_asr, mock_vad, mock_tts):
        """测试清理."""
        voice_manager._initialized = True
        await voice_manager.cleanup()

        mock_asr.cleanup.assert_called_once()
        mock_vad.cleanup.assert_called_once()
        mock_tts.cleanup.assert_called_once()
        assert not voice_manager.is_initialized

    async def test_context_manager(self, voice_manager, mock_asr):
        """测试上下文管理器."""
        async with voice_manager:
            mock_asr.initialize.assert_called_once()

        mock_asr.cleanup.assert_called_once()

    async def test_transcribe_audio(self, voice_manager, mock_asr):
        """测试音频转录."""
        await voice_manager.initialize()
        audio_data = b"fake_audio"

        result = await voice_manager.transcribe_audio(audio_data, language="zh")

        assert result == "你好世界"
        mock_asr.transcribe.assert_called_once_with(audio_data, "zh")

    async def test_transcribe_audio_not_initialized(self, voice_manager):
        """测试未初始化时转录失败."""
        with pytest.raises(VoiceException, match="未初始化"):
            await voice_manager.transcribe_audio(b"fake_audio")

    async def test_detect_speech(self, voice_manager, mock_vad):
        """测试语音检测."""
        await voice_manager.initialize()
        audio_chunk = b"fake_audio_chunk"

        result = await voice_manager.detect_speech(audio_chunk)

        assert result is True
        mock_vad.is_speech.assert_called_once_with(audio_chunk, 16000)

    async def test_synthesize_speech(self, voice_manager, mock_tts):
        """测试语音合成."""
        await voice_manager.initialize()
        text = "测试文本"

        result = await voice_manager.synthesize_speech(text)

        assert result == b"fake_audio_data"
        mock_tts.synthesize.assert_called_once()

    async def test_process_voice_input_with_vad(self, voice_manager, mock_asr, mock_vad):
        """测试带 VAD 的语音输入处理."""
        await voice_manager.initialize()
        audio_data = b"fake_audio"

        result = await voice_manager.process_voice_input(audio_data, language="zh", use_vad=True)

        assert result == "你好世界"
        mock_vad.is_speech.assert_called_once()
        mock_asr.transcribe.assert_called_once()

    async def test_process_voice_input_no_speech(self, voice_manager, mock_vad):
        """测试无语音的输入处理."""
        await voice_manager.initialize()
        mock_vad.is_speech = AsyncMock(return_value=False)
        audio_data = b"fake_audio"

        result = await voice_manager.process_voice_input(audio_data, use_vad=True)

        assert result is None
        mock_vad.is_speech.assert_called_once()

    async def test_has_asr(self, voice_manager):
        """测试 ASR 可用性检查."""
        assert voice_manager.has_asr is True

    async def test_has_vad(self, voice_manager):
        """测试 VAD 可用性检查."""
        assert voice_manager.has_vad is True

    async def test_has_tts(self, voice_manager):
        """测试 TTS 可用性检查."""
        assert voice_manager.has_tts is True

    async def test_manager_without_components(self):
        """测试没有组件的 Manager."""
        manager = VoiceManager()

        assert not manager.has_asr
        assert not manager.has_vad
        assert not manager.has_tts

    async def test_synthesize_without_tts(self):
        """测试没有 TTS 时合成失败."""
        manager = VoiceManager()
        await manager.initialize()

        with pytest.raises(VoiceException, match="TTS 组件未配置"):
            await manager.synthesize_speech("test")

    async def test_transcribe_without_asr(self):
        """测试没有 ASR 时转录失败."""
        manager = VoiceManager()
        await manager.initialize()

        with pytest.raises(VoiceException, match="ASR 组件未配置"):
            await manager.transcribe_audio(b"fake_audio")
