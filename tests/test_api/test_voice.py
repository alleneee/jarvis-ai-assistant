"""Voice API 集成测试."""

import base64
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def mock_voice_manager():
    """创建 Mock VoiceManager."""
    manager = AsyncMock()
    manager.is_initialized = True
    manager.has_asr = True
    manager.has_vad = True
    manager.has_tts = True
    manager.transcribe_audio = AsyncMock(return_value="你好世界")
    manager.synthesize_speech = AsyncMock(return_value=b"fake_audio_data")
    manager.process_voice_input = AsyncMock(return_value="测试输入")
    manager.detect_speech = AsyncMock(return_value=True)
    manager.asr = AsyncMock()
    manager.asr.supported_languages = ["zh", "en"]
    manager.tts = AsyncMock()
    manager.tts.available_voices = ["zh-CN-XiaoxiaoNeural"]
    manager.tts.default_voice = "zh-CN-XiaoxiaoNeural"
    return manager


@pytest.fixture
async def client():
    """创建测试客户端."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


class TestVoiceAPI:
    """Voice API 测试类."""

    @patch("app.api.v1.voice.get_voice_manager")
    async def test_transcribe_audio(self, mock_get_vm, client, mock_voice_manager):
        """测试音频转录端点."""
        mock_get_vm.return_value = mock_voice_manager
        audio_data = b"fake_audio_data"
        audio_base64 = base64.b64encode(audio_data).decode("utf-8")

        response = await client.post(
            "/api/v1/voice/transcribe",
            json={
                "audio_base64": audio_base64,
                "language": "zh",
                "use_vad": True,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["text"] == "你好世界"
        assert "duration_ms" in data
        mock_voice_manager.process_voice_input.assert_called_once()

    @patch("app.api.v1.voice.get_voice_manager")
    async def test_synthesize_speech(self, mock_get_vm, client, mock_voice_manager):
        """测试语音合成端点."""
        mock_get_vm.return_value = mock_voice_manager

        response = await client.post(
            "/api/v1/voice/synthesize",
            json={
                "text": "测试文本",
                "voice": "zh-CN-XiaoxiaoNeural",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert "audio_base64" in data
        assert data["duration_ms"] >= 0
        mock_voice_manager.synthesize_speech.assert_called_once()

    @patch("app.api.v1.voice.get_voice_manager")
    async def test_vad(self, mock_get_vm, client, mock_voice_manager):
        """测试 VAD 端点."""
        mock_get_vm.return_value = mock_voice_manager
        audio_data = b"fake_audio_data"
        audio_base64 = base64.b64encode(audio_data).decode("utf-8")

        response = await client.post(
            "/api/v1/voice/vad",
            json={
                "audio_base64": audio_base64,
                "sample_rate": 16000,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["has_speech"] is True
        mock_voice_manager.detect_speech.assert_called_once()

    @patch("app.api.v1.voice.get_voice_manager")
    async def test_voice_info(self, mock_get_vm, client, mock_voice_manager):
        """测试语音信息端点."""
        mock_get_vm.return_value = mock_voice_manager

        response = await client.get("/api/v1/voice/info")

        assert response.status_code == 200
        data = response.json()
        assert data["asr_enabled"] is True
        assert data["vad_enabled"] is True
        assert data["tts_enabled"] is True
        assert "supported_languages" in data
        assert "available_voices" in data

    @patch("app.api.v1.voice.get_voice_manager")
    async def test_transcribe_asr_unavailable(self, mock_get_vm, client, mock_voice_manager):
        """测试 ASR 不可用时的错误."""
        mock_voice_manager.has_asr = False
        mock_get_vm.return_value = mock_voice_manager

        audio_data = b"fake_audio_data"
        audio_base64 = base64.b64encode(audio_data).decode("utf-8")

        response = await client.post(
            "/api/v1/voice/transcribe",
            json={"audio_base64": audio_base64},
        )

        assert response.status_code == 503
        assert "ASR service not available" in response.json()["detail"]

    @patch("app.api.v1.voice.get_voice_manager")
    async def test_synthesize_tts_unavailable(self, mock_get_vm, client, mock_voice_manager):
        """测试 TTS 不可用时的错误."""
        mock_voice_manager.has_tts = False
        mock_get_vm.return_value = mock_voice_manager

        response = await client.post(
            "/api/v1/voice/synthesize",
            json={"text": "测试"},
        )

        assert response.status_code == 503
        assert "TTS service not available" in response.json()["detail"]

    @patch("app.api.v1.voice.get_voice_manager")
    async def test_vad_unavailable(self, mock_get_vm, client, mock_voice_manager):
        """测试 VAD 不可用时的错误."""
        mock_voice_manager.has_vad = False
        mock_get_vm.return_value = mock_voice_manager

        audio_data = b"fake_audio_data"
        audio_base64 = base64.b64encode(audio_data).decode("utf-8")

        response = await client.post(
            "/api/v1/voice/vad",
            json={"audio_base64": audio_base64},
        )

        assert response.status_code == 503
        assert "VAD service not available" in response.json()["detail"]
