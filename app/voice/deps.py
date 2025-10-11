"""
语音模块依赖注入.

提供工厂函数用于创建配置完善的语音组件.
"""

import logging
from functools import lru_cache

from app.config import get_settings
from app.voice.edge_tts import EdgeTTSImplementation
from app.voice.funasr import FunASRImplementation
from app.voice.kokoro_tts import KokoroTTSImplementation
from app.voice.manager import VoiceManager
from app.voice.protocols import ASRProtocol, TTSProtocol, VADProtocol
from app.voice.silero_vad import SileroVADImplementation

logger = logging.getLogger(__name__)


@lru_cache
def get_voice_manager_cached() -> VoiceManager:
    """
    获取缓存的 Voice Manager 实例 (单例模式).

    Returns:
        已配置的 VoiceManager 实例

    Note:
        返回的是未初始化的管理器,使用前需调用 initialize() 方法.
    """
    settings = get_settings()
    voice_config = settings.voice_config

    # 使用官方推荐参数创建 ASR 组件
    asr: ASRProtocol | None = None
    if voice_config.asr_enabled:
        try:
            asr = FunASRImplementation(
                model_dir=voice_config.asr_model_dir,
                device=voice_config.asr_device,
                vad_max_single_segment_time=voice_config.asr_vad_max_single_segment_time,
                batch_size_s=voice_config.asr_batch_size_s,
                merge_vad=voice_config.asr_merge_vad,
                merge_length_s=voice_config.asr_merge_length_s,
            )
            logger.info("ASR component configured with official FunASR parameters")
        except Exception as e:
            logger.warning(f"Failed to configure ASR: {e}")

    # 创建 VAD 组件
    vad: VADProtocol | None = None
    if voice_config.vad_enabled:
        try:
            vad = SileroVADImplementation(
                threshold=voice_config.vad_threshold,
                min_silence_duration_ms=voice_config.vad_min_silence_ms,
                speech_pad_ms=voice_config.vad_speech_pad_ms,
            )
            logger.info("VAD component configured")
        except Exception as e:
            logger.warning(f"Failed to configure VAD: {e}")

    # 根据引擎选择创建 TTS 组件
    tts: TTSProtocol | None = None
    if voice_config.tts_enabled:
        try:
            if voice_config.tts_engine == "kokoro":
                # 使用本地 Kokoro TTS
                tts = KokoroTTSImplementation(
                    model_path=voice_config.kokoro_model_path,
                    voices_path=voice_config.kokoro_voices_path,
                    device=voice_config.asr_device,  # 复用 ASR 设备设置
                    default_voice=voice_config.kokoro_default_voice,
                    default_speed=voice_config.kokoro_speed,
                )
                logger.info("Kokoro TTS component configured (local)")
            else:
                # 使用云端 Edge TTS (默认)
                tts = EdgeTTSImplementation(
                    default_voice=voice_config.tts_default_voice,
                    rate=voice_config.tts_rate,
                    volume=voice_config.tts_volume,
                    pitch=voice_config.tts_pitch,
                )
                logger.info("Edge TTS component configured (cloud)")
        except Exception as e:
            logger.warning(f"Failed to configure TTS: {e}")

    # 创建 Voice Manager
    manager = VoiceManager(asr=asr, vad=vad, tts=tts)
    logger.info("Voice Manager created")

    return manager


def get_voice_manager() -> VoiceManager:
    """
    获取 Voice Manager 实例用于依赖注入.

    Returns:
        VoiceManager 实例

    Usage:
        ```python
        async def my_function(voice_manager: VoiceManager = Depends(get_voice_manager)):
            async with voice_manager:  # 自动初始化
                text = await voice_manager.transcribe_audio(audio_data)
        ```
    """
    return get_voice_manager_cached()
