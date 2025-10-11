"""
语音模块异常定义.

语音处理错误的自定义异常层次结构.
"""

from app.core.exceptions import JarvisBaseException


class VoiceException(JarvisBaseException):
    """所有语音相关错误的基础异常."""

    pass


class ASRException(VoiceException):
    """ASR (语音识别) 操作中引发的异常."""

    pass


class VADException(VoiceException):
    """VAD (语音活动检测) 操作中引发的异常."""

    pass


class TTSException(VoiceException):
    """TTS (语音合成) 操作中引发的异常."""

    pass


class AudioProcessingException(VoiceException):
    """音频处理操作中引发的异常."""

    pass


class ModelNotInitializedException(VoiceException):
    """尝试使用未初始化的模型时引发的异常."""

    def __init__(self, model_type: str):
        super().__init__(f"{model_type} 模型未初始化,请先调用 initialize() 方法.")
        self.model_type = model_type
