"""FunASR 模型测试."""

import asyncio
from pathlib import Path

import pytest

from app.voice.funasr import FunASRImplementation


@pytest.fixture
def funasr_model_path():
    """FunASR 模型路径."""
    model_path = Path(__file__).parent.parent.parent / "models" / "funasr"
    if not model_path.exists():
        pytest.skip(f"FunASR model not found at {model_path}")
    return model_path


@pytest.fixture
def test_audio_files(funasr_model_path):
    """测试音频文件."""
    example_dir = funasr_model_path / "example"
    if not example_dir.exists():
        pytest.skip(f"Example directory not found at {example_dir}")

    audio_files = {
        "zh": example_dir / "zh.mp3",
        "en": example_dir / "en.mp3",
        "ja": example_dir / "ja.mp3",
        "ko": example_dir / "ko.mp3",
        "yue": example_dir / "yue.mp3",
    }

    # 验证所有测试文件存在
    missing_files = [lang for lang, path in audio_files.items() if not path.exists()]
    if missing_files:
        pytest.skip(f"Missing audio files for languages: {', '.join(missing_files)}")

    return audio_files


@pytest.mark.asyncio
class TestFunASRImplementation:
    """FunASR 实现测试类."""

    async def test_initialization(self, funasr_model_path):
        """测试模型初始化."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(
            model_dir=funasr_model_path,
            device="cpu",
        )

        assert not asr.is_ready
        assert asr.supported_languages == ["zh", "en", "ja", "ko", "yue", "auto"]

        await asr.initialize()

        assert asr.is_ready
        assert asr._model is not None

        await asr.cleanup()
        assert not asr.is_ready

    async def test_transcribe_chinese(self, funasr_model_path, test_audio_files):
        """测试中文语音识别."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            # 测试中文音频
            text = await asr.transcribe(test_audio_files["zh"], language="zh")

            assert isinstance(text, str)
            assert len(text) > 0
            print(f"\n中文识别结果: {text}")

            # 验证识别结果不为空且合理
            assert len(text.strip()) > 0

        finally:
            await asr.cleanup()

    async def test_transcribe_english(self, funasr_model_path, test_audio_files):
        """测试英文语音识别."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            # 测试英文音频
            text = await asr.transcribe(test_audio_files["en"], language="en")

            assert isinstance(text, str)
            assert len(text) > 0
            print(f"\n英文识别结果: {text}")

        finally:
            await asr.cleanup()

    async def test_transcribe_auto_language(self, funasr_model_path, test_audio_files):
        """测试自动语言检测."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            # 测试自动语言检测（中文）
            text = await asr.transcribe(test_audio_files["zh"], language="auto")

            assert isinstance(text, str)
            assert len(text) > 0
            print(f"\n自动检测（中文）: {text}")

        finally:
            await asr.cleanup()

    async def test_transcribe_japanese(self, funasr_model_path, test_audio_files):
        """测试日语语音识别."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            # 测试日语音频
            text = await asr.transcribe(test_audio_files["ja"], language="ja")

            assert isinstance(text, str)
            assert len(text) > 0
            print(f"\n日语识别结果: {text}")

        finally:
            await asr.cleanup()

    async def test_transcribe_korean(self, funasr_model_path, test_audio_files):
        """测试韩语语音识别."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            # 测试韩语音频
            text = await asr.transcribe(test_audio_files["ko"], language="ko")

            assert isinstance(text, str)
            assert len(text) > 0
            print(f"\n韩语识别结果: {text}")

        finally:
            await asr.cleanup()

    async def test_transcribe_cantonese(self, funasr_model_path, test_audio_files):
        """测试粤语语音识别."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            # 测试粤语音频
            text = await asr.transcribe(test_audio_files["yue"], language="yue")

            assert isinstance(text, str)
            assert len(text) > 0
            print(f"\n粤语识别结果: {text}")

        finally:
            await asr.cleanup()

    async def test_transcribe_with_bytes(self, funasr_model_path, test_audio_files):
        """测试使用字节数据进行识别."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            # 读取音频文件为字节
            audio_bytes = test_audio_files["zh"].read_bytes()

            # 测试字节输入
            text = await asr.transcribe(audio_bytes, language="zh")

            assert isinstance(text, str)
            assert len(text) > 0
            print(f"\n字节输入识别结果: {text}")

        finally:
            await asr.cleanup()

    async def test_multiple_transcriptions(self, funasr_model_path, test_audio_files):
        """测试连续多次识别."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            # 连续识别多个文件
            results = {}
            for lang in ["zh", "en"]:
                text = await asr.transcribe(test_audio_files[lang], language=lang)
                results[lang] = text
                assert len(text) > 0

            print(f"\n连续识别结果: {results}")

        finally:
            await asr.cleanup()


@pytest.mark.asyncio
class TestFunASRPerformance:
    """FunASR 性能测试."""

    async def test_initialization_time(self, funasr_model_path):
        """测试初始化时间."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        import time

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")

        start_time = time.time()
        await asr.initialize()
        init_time = time.time() - start_time

        print(f"\n模型初始化耗时: {init_time:.2f} 秒")
        assert init_time < 30  # 初始化应在30秒内完成

        await asr.cleanup()

    async def test_transcription_time(self, funasr_model_path, test_audio_files):
        """测试识别耗时."""
        try:
            from funasr import AutoModel  # noqa: F401
        except ImportError:
            pytest.skip("FunASR library not installed")

        import time

        asr = FunASRImplementation(model_dir=funasr_model_path, device="cpu")
        await asr.initialize()

        try:
            start_time = time.time()
            await asr.transcribe(test_audio_files["zh"], language="zh")
            transcribe_time = time.time() - start_time

            print(f"\n识别耗时: {transcribe_time:.2f} 秒")
            # 根据音频长度合理设置超时时间
            assert transcribe_time < 10

        finally:
            await asr.cleanup()
