"""Kokoro TTS 模型测试."""

import tempfile
from pathlib import Path

import pytest

from app.voice.kokoro_tts import KokoroTTSImplementation


@pytest.fixture
def kokoro_model_path():
    """Kokoro 模型路径 (目录或文件)."""
    model_dir = Path(__file__).parent.parent.parent / "models" / "kokoro"

    # 优先返回目录路径（推荐）
    if model_dir.exists() and (model_dir / "voices").exists():
        return model_dir

    # 尝试不同的模型文件名作为后备
    model_candidates = [
        model_dir / "kokoro-v1_1-zh.pth",
        model_dir / "model.pt",
        model_dir / "model.pth",
    ]

    for model_path in model_candidates:
        if model_path.exists():
            return model_path

    pytest.skip(f"Kokoro model not found in {model_dir}")
    return None


@pytest.mark.asyncio
class TestKokoroTTSImplementation:
    """Kokoro TTS 实现测试类."""

    async def test_initialization(self, kokoro_model_path):
        """测试模型初始化."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )

        assert not tts.is_ready
        assert len(tts.available_voices) == 0

        await tts.initialize()

        assert tts.is_ready
        assert tts._kmodel is not None
        assert len(tts.available_voices) > 0

        print(f"\n可用声音数量: {len(tts.available_voices)}")
        print(f"声音列表: {tts.available_voices[:5]}...")  # 显示前5个

        await tts.cleanup()
        assert not tts.is_ready

    async def test_synthesize_chinese_female(self, kokoro_model_path):
        """测试中文女声合成."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            # 查找中文女声
            chinese_female_voices = tts.get_voices_by_language("zf")
            if not chinese_female_voices:
                pytest.skip("No Chinese female voices available")

            voice = chinese_female_voices[0]
            test_text = "你好，这是一个测试。"

            # 合成音频（返回字节）
            audio_data = await tts.synthesize(text=test_text, voice=voice)

            assert isinstance(audio_data, bytes)
            assert len(audio_data) > 0
            print(f"\n使用声音 {voice} 合成了 {len(audio_data)} 字节音频")

        finally:
            await tts.cleanup()

    async def test_synthesize_chinese_male(self, kokoro_model_path):
        """测试中文男声合成."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            # 查找中文男声
            chinese_male_voices = tts.get_voices_by_language("zm")
            if not chinese_male_voices:
                pytest.skip("No Chinese male voices available")

            voice = chinese_male_voices[0]
            test_text = "这是男声测试。"

            audio_data = await tts.synthesize(text=test_text, voice=voice)

            assert isinstance(audio_data, bytes)
            assert len(audio_data) > 0
            print(f"\n使用声音 {voice} 合成了 {len(audio_data)} 字节音频")

        finally:
            await tts.cleanup()

    async def test_synthesize_english(self, kokoro_model_path):
        """测试英文合成."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            # 查找美式英语声音
            english_voices = tts.get_voices_by_language("af")
            if not english_voices:
                pytest.skip("No American English voices available")

            voice = english_voices[0]
            test_text = "Hello, this is a test."

            audio_data = await tts.synthesize(text=test_text, voice=voice, lang_code="a")

            assert isinstance(audio_data, bytes)
            assert len(audio_data) > 0
            print(f"\n使用声音 {voice} 合成了 {len(audio_data)} 字节音频")

        finally:
            await tts.cleanup()

    async def test_synthesize_to_file(self, kokoro_model_path):
        """测试保存到文件."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            chinese_female_voices = tts.get_voices_by_language("zf")
            if not chinese_female_voices:
                pytest.skip("No Chinese female voices available")

            voice = chinese_female_voices[0]
            test_text = "保存到文件测试。"

            # 使用临时文件
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                output_path = Path(tmp.name)

            try:
                result = await tts.synthesize(text=test_text, voice=voice, output_path=output_path)

                assert isinstance(result, Path)
                assert output_path.exists()
                assert output_path.stat().st_size > 0

                print(f"\n音频已保存到: {output_path}")
                print(f"文件大小: {output_path.stat().st_size} 字节")

            finally:
                # 清理临时文件
                if output_path.exists():
                    output_path.unlink()

        finally:
            await tts.cleanup()

    async def test_synthesize_with_speed(self, kokoro_model_path):
        """测试语速控制."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            chinese_female_voices = tts.get_voices_by_language("zf")
            if not chinese_female_voices:
                pytest.skip("No Chinese female voices available")

            voice = chinese_female_voices[0]
            test_text = "语速测试。"

            # 测试不同语速
            speeds = [0.8, 1.0, 1.2]
            results = {}

            for speed in speeds:
                audio_data = await tts.synthesize(text=test_text, voice=voice, speed=speed)
                results[speed] = len(audio_data)

            print(f"\n不同语速的音频大小: {results}")

            # 验证不同语速产生不同大小的音频
            assert len(set(results.values())) > 1

        finally:
            await tts.cleanup()

    async def test_synthesize_stream(self, kokoro_model_path):
        """测试流式合成."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            chinese_female_voices = tts.get_voices_by_language("zf")
            if not chinese_female_voices:
                pytest.skip("No Chinese female voices available")

            voice = chinese_female_voices[0]
            test_text = "流式合成测试。"

            chunks = []
            async for chunk in tts.synthesize_stream(text=test_text, voice=voice):
                chunks.append(chunk)

            assert len(chunks) > 0
            total_bytes = sum(len(chunk) for chunk in chunks)
            assert total_bytes > 0

            print(f"\n流式合成产生了 {len(chunks)} 个音频块，共 {total_bytes} 字节")

        finally:
            await tts.cleanup()

    async def test_get_voice_info(self, kokoro_model_path):
        """测试获取声音信息."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            if not tts.available_voices:
                pytest.skip("No voices available")

            voice = tts.available_voices[0]
            info = await tts.get_voice_info(voice)

            assert isinstance(info, dict)
            assert info["name"] == voice
            assert info["type"] == "local"
            assert info["model"] == "kokoro"
            assert "path" in info

            print(f"\n声音信息: {info}")

        finally:
            await tts.cleanup()

    async def test_multiple_syntheses(self, kokoro_model_path):
        """测试连续多次合成."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            chinese_female_voices = tts.get_voices_by_language("zf")
            if not chinese_female_voices:
                pytest.skip("No Chinese female voices available")

            voice = chinese_female_voices[0]
            texts = ["第一句测试。", "第二句测试。", "第三句测试。"]

            results = []
            for text in texts:
                audio_data = await tts.synthesize(text=text, voice=voice)
                results.append(len(audio_data))

            assert all(size > 0 for size in results)
            print(f"\n连续合成结果: {results} 字节")

        finally:
            await tts.cleanup()


@pytest.mark.asyncio
class TestKokoroTTSPerformance:
    """Kokoro TTS 性能测试."""

    async def test_initialization_time(self, kokoro_model_path):
        """测试初始化时间."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        import time

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )

        start_time = time.time()
        await tts.initialize()
        init_time = time.time() - start_time

        print(f"\n模型初始化耗时: {init_time:.2f} 秒")
        assert init_time < 30  # 初始化应在30秒内完成

        await tts.cleanup()

    async def test_synthesis_time(self, kokoro_model_path):
        """测试合成耗时."""
        try:
            from kokoro import KPipeline  # noqa: F401
        except ImportError:
            pytest.skip("Kokoro library not installed")

        import time

        tts = KokoroTTSImplementation(
            model_path=kokoro_model_path,
            device="cpu",
        )
        await tts.initialize()

        try:
            chinese_female_voices = tts.get_voices_by_language("zf")
            if not chinese_female_voices:
                pytest.skip("No Chinese female voices available")

            voice = chinese_female_voices[0]
            test_text = "这是一个性能测试，用于测量语音合成的速度。"

            start_time = time.time()
            await tts.synthesize(text=test_text, voice=voice)
            synthesis_time = time.time() - start_time

            print(f"\n合成耗时: {synthesis_time:.2f} 秒")
            # 短文本合成应该很快
            assert synthesis_time < 5

        finally:
            await tts.cleanup()
