"""
Jarvis AI 助手的语音模块.

提供 ASR (自动语音识别)、VAD (语音活动检测) 和 TTS (文本转语音) 功能,
采用简洁的 Python 架构设计.

使用基于 Protocol 的类型提示 (结构化子类型) 而非抽象基类,
遵循 Python 最佳实践.
"""

from app.voice.edge_tts import EdgeTTSImplementation
from app.voice.funasr import FunASRImplementation
from app.voice.kokoro_tts import KokoroTTSImplementation
from app.voice.manager import VoiceManager
from app.voice.protocols import ASRProtocol, TTSProtocol, VADProtocol
from app.voice.silero_vad import SileroVADImplementation

__all__ = [
    # 管理器
    "VoiceManager",
    # 协议 (类型提示)
    "ASRProtocol",
    "VADProtocol",
    "TTSProtocol",
    # 实现类
    "FunASRImplementation",
    "SileroVADImplementation",
    "EdgeTTSImplementation",
    "KokoroTTSImplementation",
]
