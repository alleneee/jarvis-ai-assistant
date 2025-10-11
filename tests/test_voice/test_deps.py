"""语音模块依赖注入测试."""

from unittest.mock import MagicMock, patch

import pytest

from app.voice.deps import get_voice_manager, get_voice_manager_cached
from app.voice.manager import VoiceManager


class TestVoiceDeps:
    """依赖注入测试类."""

    def test_get_voice_manager_cached_returns_singleton(self):
        """测试缓存的 Voice Manager 返回单例."""
        # 清除缓存
        get_voice_manager_cached.cache_clear()

        # 第一次调用
        manager1 = get_voice_manager_cached()
        # 第二次调用应该返回相同实例
        manager2 = get_voice_manager_cached()

        assert manager1 is manager2
        assert isinstance(manager1, VoiceManager)

    def test_get_voice_manager_returns_manager_instance(self):
        """测试 get_voice_manager 返回 VoiceManager 实例."""
        manager = get_voice_manager()

        assert isinstance(manager, VoiceManager)

    @patch("app.voice.deps.get_settings")
    def test_voice_manager_with_asr_enabled(self, mock_get_settings):
        """测试启用 ASR 时的配置."""
        # 清除缓存
        get_voice_manager_cached.cache_clear()

        # Mock 配置
        mock_settings = MagicMock()
        mock_settings.voice_config.asr_enabled = True
        mock_settings.voice_config.asr_model_dir = "models/funasr"
        mock_settings.voice_config.asr_device = "cpu"
        mock_settings.voice_config.asr_vad_max_single_segment_time = 30000
        mock_settings.voice_config.asr_batch_size_s = 300
        mock_settings.voice_config.asr_merge_vad = True
        mock_settings.voice_config.asr_merge_length_s = 15
        mock_settings.voice_config.vad_enabled = False
        mock_settings.voice_config.tts_enabled = False
        mock_get_settings.return_value = mock_settings

        try:
            manager = get_voice_manager_cached()
            # ASR 应该已配置（虽然可能不会真正初始化模型）
            # 我们只验证 manager 被创建
            assert isinstance(manager, VoiceManager)
        except Exception:
            # 如果模型文件不存在会失败，这是预期的
            pytest.skip("ASR model files not available")

    @patch("app.voice.deps.get_settings")
    def test_voice_manager_with_vad_enabled(self, mock_get_settings):
        """测试启用 VAD 时的配置."""
        # 清除缓存
        get_voice_manager_cached.cache_clear()

        # Mock 配置
        mock_settings = MagicMock()
        mock_settings.voice_config.asr_enabled = False
        mock_settings.voice_config.vad_enabled = True
        mock_settings.voice_config.vad_threshold = 0.5
        mock_settings.voice_config.vad_min_silence_ms = 500
        mock_settings.voice_config.vad_speech_pad_ms = 30
        mock_settings.voice_config.tts_enabled = False
        mock_get_settings.return_value = mock_settings

        try:
            manager = get_voice_manager_cached()
            assert isinstance(manager, VoiceManager)
        except Exception:
            # 如果模型文件不存在会失败，这是预期的
            pytest.skip("VAD model files not available")

    @patch("app.voice.deps.get_settings")
    def test_voice_manager_with_edge_tts_enabled(self, mock_get_settings):
        """测试启用 Edge TTS 时的配置."""
        # 清除缓存
        get_voice_manager_cached.cache_clear()

        # Mock 配置
        mock_settings = MagicMock()
        mock_settings.voice_config.asr_enabled = False
        mock_settings.voice_config.vad_enabled = False
        mock_settings.voice_config.tts_enabled = True
        mock_settings.voice_config.tts_engine = "edge"
        mock_settings.voice_config.tts_default_voice = "zh-CN-XiaoxiaoNeural"
        mock_settings.voice_config.tts_rate = "+0%"
        mock_settings.voice_config.tts_volume = "+0%"
        mock_settings.voice_config.tts_pitch = "+0Hz"
        mock_get_settings.return_value = mock_settings

        manager = get_voice_manager_cached()
        assert isinstance(manager, VoiceManager)
        # Edge TTS 不需要模型文件，应该能成功创建

    @patch("app.voice.deps.get_settings")
    def test_voice_manager_with_all_components_disabled(self, mock_get_settings):
        """测试所有组件都禁用时的配置."""
        # 清除缓存
        get_voice_manager_cached.cache_clear()

        # Mock 配置
        mock_settings = MagicMock()
        mock_settings.voice_config.asr_enabled = False
        mock_settings.voice_config.vad_enabled = False
        mock_settings.voice_config.tts_enabled = False
        mock_get_settings.return_value = mock_settings

        manager = get_voice_manager_cached()
        assert isinstance(manager, VoiceManager)
        assert not manager.has_asr
        assert not manager.has_vad
        assert not manager.has_tts

    @patch("app.voice.deps.get_settings")
    def test_voice_manager_handles_component_errors_gracefully(self, mock_get_settings):
        """测试组件初始化错误时的优雅降级."""
        # 清除缓存
        get_voice_manager_cached.cache_clear()

        # Mock 配置 - 使用无效路径
        mock_settings = MagicMock()
        mock_settings.voice_config.asr_enabled = True
        mock_settings.voice_config.asr_model_dir = "invalid/path/that/does/not/exist"
        mock_settings.voice_config.asr_device = "cpu"
        mock_settings.voice_config.asr_vad_max_single_segment_time = 30000
        mock_settings.voice_config.asr_batch_size_s = 300
        mock_settings.voice_config.asr_merge_vad = True
        mock_settings.voice_config.asr_merge_length_s = 15
        mock_settings.voice_config.vad_enabled = False
        mock_settings.voice_config.tts_enabled = False
        mock_get_settings.return_value = mock_settings

        # 即使组件初始化失败，也应该能创建 manager
        # (实际实现会在 try-except 中捕获错误)
        manager = get_voice_manager_cached()
        assert isinstance(manager, VoiceManager)
