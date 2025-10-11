# 语音模块文档

## 概述

Jarvis 语音模块提供了完整的语音输入输出功能，基于 bailing 项目的架构设计，严格遵循 SOLID 原则，支持多种语音处理技术。

## 核心功能

### 1. ASR (自动语音识别)
- **实现**: FunASR (SenseVoice 模型)
- **支持语言**: 中文、英文、日语、韩语、粤语
- **特性**:
  - 高准确率的语音识别
  - 支持长音频和流式处理
  - 多语言自动检测

### 2. VAD (语音活动检测)
- **实现**: Silero VAD
- **功能**:
  - 检测音频中是否包含语音
  - 识别语音片段边界
  - 过滤静音和噪音
- **可配置**: 检测阈值、静音时长、语音填充

### 3. TTS (语音合成)
- **实现**: Microsoft Edge TTS
- **特性**:
  - 230+ 神经语音
  - 120+ 语言支持
  - 可调节语速、音量、音调
  - 支持流式合成

## 架构设计

### SOLID 原则应用

```
app/voice/
├── interfaces/          # 抽象接口层 (DIP - 依赖倒置原则)
│   ├── asr.py          # ASR 接口定义
│   ├── vad.py          # VAD 接口定义
│   └── tts.py          # TTS 接口定义
├── implementations/     # 具体实现层 (OCP - 开闭原则)
│   ├── funasr_impl.py  # FunASR 实现
│   ├── silero_vad_impl.py # Silero VAD 实现
│   └── edge_tts_impl.py   # Edge TTS 实现
├── manager.py          # VoiceManager 协调器 (SRP - 单一职责)
├── config.py           # 配置管理 (Pydantic Settings)
├── deps.py             # 依赖注入工厂
└── exceptions.py       # 自定义异常体系
```

### 设计模式

**1. 抽象工厂模式**: 所有语音组件都基于抽象接口定义
```python
class ASRInterface(ABC):
    @abstractmethod
    async def transcribe(self, audio_data: Union[bytes, Path],
                        language: Optional[str] = None) -> str:
        pass
```

**2. 策略模式**: VoiceManager 可以使用不同的 ASR/VAD/TTS 实现
```python
voice_manager = VoiceManager(
    asr=FunASRImplementation(),  # 可替换为其他 ASR 实现
    vad=SileroVADImplementation(),
    tts=EdgeTTSImplementation()
)
```

**3. 依赖注入**: 通过工厂函数创建组件
```python
@lru_cache
def get_voice_manager_cached() -> VoiceManager:
    settings = get_voice_settings()
    asr = FunASRImplementation(model_dir=settings.asr_model_dir)
    vad = SileroVADImplementation(threshold=settings.vad_threshold)
    tts = EdgeTTSImplementation(default_voice=settings.tts_default_voice)
    return VoiceManager(asr=asr, vad=vad, tts=tts)
```

**4. 上下文管理器**: 自动资源管理
```python
async with voice_manager:
    text = await voice_manager.transcribe_audio(audio_data)
    audio = await voice_manager.synthesize_speech(text)
```

## 安装配置

### 1. 安装依赖

```bash
# 更新依赖
uv pip install -e .

# 或使用 pip
pip install funasr silero-vad edge-tts torch torchaudio
```

### 2. 下载 ASR 模型

```bash
# 下载 SenseVoice 模型
mkdir -p models
cd models
git lfs clone https://www.modelscope.cn/iic/SenseVoiceSmall.git
```

### 3. 环境变量配置

在 `.env` 文件中配置:

```bash
# ASR 配置
VOICE_ASR_ENABLED=true
VOICE_ASR_MODEL_DIR=models/funasr
VOICE_ASR_DEVICE=cpu  # 或 cuda
VOICE_ASR_BATCH_SIZE=1

# VAD 配置
VOICE_VAD_ENABLED=true
VOICE_VAD_THRESHOLD=0.5
VOICE_VAD_MIN_SILENCE_MS=300
VOICE_VAD_SPEECH_PAD_MS=30

# TTS 配置
VOICE_TTS_ENABLED=true
VOICE_TTS_DEFAULT_VOICE=zh-CN-XiaoxiaoNeural
VOICE_TTS_RATE=+0%
VOICE_TTS_VOLUME=+0%
VOICE_TTS_PITCH=+0Hz

# 音频参数
VOICE_AUDIO_SAMPLE_RATE=16000
VOICE_AUDIO_CHUNK_SIZE=512
```

## API 使用指南

### REST API 端点

#### 1. 语音转录 (ASR)

```http
POST /api/v1/voice/transcribe
Content-Type: application/json

{
  "audio_base64": "base64_encoded_audio_data",
  "language": "zh",
  "use_vad": true
}
```

响应:
```json
{
  "text": "识别出的文本内容",
  "detected_language": "zh",
  "duration_ms": 150.5
}
```

#### 2. 语音合成 (TTS)

```http
POST /api/v1/voice/synthesize
Content-Type: application/json

{
  "text": "要合成的文本",
  "voice": "zh-CN-XiaoxiaoNeural",
  "rate": "+10%",
  "volume": "+0%",
  "pitch": "+0Hz"
}
```

响应:
```json
{
  "audio_base64": "base64_encoded_audio_data",
  "format": "audio/mp3",
  "duration_ms": 200.3
}
```

#### 3. 完整语音对话

```http
POST /api/v1/voice/conversation
Content-Type: application/json

{
  "audio_base64": "base64_encoded_audio_data",
  "user_id": "user123",
  "language": "zh",
  "use_vad": true,
  "synthesize_response": true,
  "voice": "zh-CN-XiaoxiaoNeural"
}
```

响应:
```json
{
  "user_message": "用户说的话",
  "assistant_message": "AI 助手的回复",
  "audio_base64": "base64_encoded_response_audio",
  "duration_ms": 500.8
}
```

#### 4. 语音活动检测 (VAD)

```http
POST /api/v1/voice/vad
Content-Type: application/json

{
  "audio_base64": "base64_encoded_audio_data",
  "sample_rate": 16000
}
```

响应:
```json
{
  "has_speech": true,
  "confidence": null,
  "segments": null
}
```

#### 5. 语音功能信息

```http
GET /api/v1/voice/info
```

响应:
```json
{
  "asr_enabled": true,
  "vad_enabled": true,
  "tts_enabled": true,
  "supported_languages": ["zh", "en", "ja", "ko", "yue"],
  "available_voices": ["zh-CN-XiaoxiaoNeural", "en-US-JennyNeural", ...],
  "default_voice": "zh-CN-XiaoxiaoNeural"
}
```

### WebSocket 实时语音对话

#### 连接协议

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/voice/ws?user_id=user123');

// 发送音频数据（二进制）
ws.send(audioDataBytes);

// 接收消息
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);

  if (message.type === 'user_text') {
    console.log('用户说:', message.data);
  } else if (message.type === 'assistant_text') {
    console.log('助手回复:', message.data);
  } else if (message.type === 'assistant_audio') {
    // Base64 编码的音频数据
    const audioData = atob(message.data);
    // 播放音频...
  }
};
```

#### 音频格式要求

- **采样率**: 16kHz
- **位深度**: 16-bit PCM
- **声道**: 单声道 (mono)
- **格式**: 原始 PCM 字节流

## 代码示例

### 基础用法（直接使用 VoiceManager）

```python
from app.voice.manager import VoiceManager
from app.voice.deps import get_voice_manager

# 获取 Voice Manager
voice_manager = get_voice_manager()

# 初始化（使用上下文管理器）
async with voice_manager:
    # 语音识别
    text = await voice_manager.transcribe_audio(
        audio_data=audio_bytes,
        language="zh"
    )

    # 语音合成
    audio = await voice_manager.synthesize_speech(
        text="你好，世界！",
        voice="zh-CN-XiaoxiaoNeural"
    )

    # 语音活动检测
    has_speech = await voice_manager.detect_speech(
        audio_chunk=audio_chunk,
        sample_rate=16000
    )
```

### 推荐用法（通过 ChatAgent）

语音功能已集成到 ChatAgent 中，推荐通过 Agent 使用：

```python
from app.agents.chat_agent import ChatAgent
from app.config import get_settings

# 创建 ChatAgent
settings = get_settings()
chat_agent = ChatAgent(settings)

# 初始化（自动初始化语音功能）
await chat_agent.initialize()

# 方式 1: 完整的语音对话流程（ASR → LLM → TTS）
result = await chat_agent.voice_chat(
    audio_data=audio_bytes,
    language="zh",
    use_vad=True,
    synthesize_response=True  # 是否合成语音响应
)

print(f"用户说: {result['user_text']}")
print(f"AI 回复: {result['assistant_text']}")
if 'assistant_audio' in result:
    # 播放音频响应
    play_audio(result['assistant_audio'])

# 方式 2: 分步使用
# 2.1 语音识别
user_text = await chat_agent.process_voice_input(
    audio_data=audio_bytes,
    language="zh"
)

# 2.2 文本对话
response_text, _, _ = await chat_agent.execute(user_text)

# 2.3 语音合成
response_audio = await chat_agent.synthesize_speech(
    text=response_text,
    voice="zh-CN-XiaoxiaoNeural"
)

# 清理
await chat_agent.cleanup()
```

### 流式语音合成

```python
async for audio_chunk in voice_manager.synthesize_speech_stream(
    text="这是一段较长的文本，将会被分段合成语音。",
    voice="zh-CN-XiaoxiaoNeural"
):
    # 实时播放音频块
    play_audio_chunk(audio_chunk)
```

## 扩展开发

### 添加新的 ASR 实现

1. 创建实现类继承 `ASRInterface`:

```python
from app.voice.interfaces.asr import ASRInterface

class MyCustomASR(ASRInterface):
    async def initialize(self) -> None:
        # 初始化模型
        pass

    async def transcribe(self, audio_data: Union[bytes, Path],
                        language: Optional[str] = None,
                        **kwargs) -> str:
        # 实现转录逻辑
        pass

    @property
    def supported_languages(self) -> list[str]:
        return ["zh", "en"]
```

2. 在 `deps.py` 中注册:

```python
from app.voice.implementations.my_custom_asr import MyCustomASR

@lru_cache
def get_voice_manager_cached() -> VoiceManager:
    asr = MyCustomASR()  # 使用自定义实现
    ...
```

### 添加新的 TTS 实现

类似 ASR，继承 `TTSInterface` 并实现所有抽象方法。

## 性能优化

### 1. 模型加载优化

FunASR 模型加载使用线程池避免阻塞事件循环:

```python
async def initialize(self) -> None:
    loop = asyncio.get_event_loop()
    self._model = await loop.run_in_executor(
        None,
        lambda: AutoModel(model=str(self.model_dir), device=self.device)
    )
```

### 2. 资源管理

使用上下文管理器确保资源正确释放:

```python
async with voice_manager:
    # 自动初始化
    result = await voice_manager.transcribe_audio(audio)
    # 自动清理
```

### 3. 缓存策略

VoiceManager 使用单例模式避免重复创建:

```python
@lru_cache
def get_voice_manager_cached() -> VoiceManager:
    ...
```

## 故障排查

### 常见问题

**1. 模型加载失败**
```
Error: Cannot load FunASR model
```
解决: 确保模型文件已正确下载到 `VOICE_ASR_MODEL_DIR` 指定的路径

**2. CUDA 不可用**
```
Warning: CUDA not available, using CPU
```
解决: 设置 `VOICE_ASR_DEVICE=cpu` 或安装 CUDA 版本的 PyTorch

**3. Edge TTS 连接失败**
```
Error: Failed to connect to Edge TTS service
```
解决: 检查网络连接，Edge TTS 需要访问 Microsoft 服务器

**4. VAD 检测不准确**
```
问题: 识别到过多噪音或漏检语音
```
解决: 调整 `VOICE_VAD_THRESHOLD` 参数（0.0-1.0）

### 日志调试

启用详细日志:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 测试

### 运行测试

```bash
# 运行所有语音模块测试
uv run pytest tests/test_voice/ -v

# 运行 API 测试
uv run pytest tests/test_api/test_voice.py -v

# 带覆盖率报告
uv run pytest tests/test_voice/ --cov=app.voice --cov-report=html
```

### 测试覆盖范围

- ✅ VoiceManager 单元测试
- ✅ API 端点集成测试
- ✅ 错误处理和异常测试
- ✅ Mock 测试避免依赖真实模型

## 最佳实践

### 1. 异步优先

所有语音处理操作都是异步的，使用 `async/await`:

```python
# ✅ 正确
text = await voice_manager.transcribe_audio(audio)

# ❌ 错误
text = voice_manager.transcribe_audio(audio)  # 返回协程对象
```

### 2. 上下文管理

使用上下文管理器自动管理资源:

```python
# ✅ 推荐
async with voice_manager:
    result = await voice_manager.transcribe_audio(audio)

# ⚠️ 手动管理
await voice_manager.initialize()
try:
    result = await voice_manager.transcribe_audio(audio)
finally:
    await voice_manager.cleanup()
```

### 3. 错误处理

捕获特定异常类型:

```python
from app.voice.exceptions import ASRException, TTSException

try:
    text = await voice_manager.transcribe_audio(audio)
except ASRException as e:
    logger.error(f"ASR failed: {e}")
except TTSException as e:
    logger.error(f"TTS failed: {e}")
```

### 4. 配置管理

使用环境变量管理配置，不要硬编码:

```python
# ✅ 推荐
from app.voice.config import get_voice_settings
settings = get_voice_settings()
threshold = settings.vad_threshold

# ❌ 避免
threshold = 0.5  # 硬编码
```

## 参考资源

- [FunASR 官方文档](https://github.com/alibaba-damo-academy/FunASR)
- [Silero VAD GitHub](https://github.com/snakers4/silero-vad)
- [Edge TTS 文档](https://github.com/rany2/edge-tts)
- [FastAPI WebSocket 指南](https://fastapi.tiangolo.com/advanced/websockets/)
- [Bailing 项目](https://github.com/wwbin2017/bailing)

## 版本历史

- **v0.1.0** (2025-01-15): 初始版本，实现基础 ASR、VAD、TTS 功能
