# 语音功能实现总结

## 项目背景

基于 bailing 项目的架构设计，为 Jarvis AI Assistant 集成语音输入输出功能，使前端可以支持语音交互。

## 设计决策

### 架构选择：技能扩展 vs 独立 Agent

**最终选择**: 将语音功能作为 **ChatAgent 的技能扩展**

**理由**:
1. **用户需求**: 前端需要支持语音输入输出，是对现有对话功能的增强，而非独立功能
2. **统一接口**: 前端只需与一个 Agent 交互，简化集成
3. **代码复用**: 复用 ChatAgent 的记忆管理、LLM 调用等基础设施
4. **优雅降级**: 语音功能不可用时不影响文本对话
5. **SOLID 原则**: 通过组合而非继承实现功能扩展

## 实现架构

### 模块划分

```
app/
├── voice/                     # 独立的语音模块（可重用）
│   ├── interfaces/            # 抽象接口层（DIP）
│   │   ├── asr.py            # ASR 接口
│   │   ├── vad.py            # VAD 接口
│   │   └── tts.py            # TTS 接口
│   ├── implementations/       # 具体实现层（OCP）
│   │   ├── funasr_impl.py    # FunASR (SenseVoice)
│   │   ├── silero_vad_impl.py # Silero VAD
│   │   └── edge_tts_impl.py   # Edge TTS
│   ├── manager.py            # VoiceManager 协调器（SRP）
│   ├── config.py             # Pydantic 配置
│   └── deps.py               # 依赖注入工厂
├── agents/
│   └── chat_agent.py         # ChatAgent（集成语音功能）
└── api/v1/
    ├── chat.py               # 文本聊天 API
    └── voice.py              # 语音相关 API
```

### ChatAgent 集成

ChatAgent 添加的语音相关属性和方法：

```python
class ChatAgent(BaseAgent):
    # 新增属性
    voice_manager: VoiceManager | None
    voice_enabled: bool

    # 自动初始化
    async def initialize(self):
        # ... 原有初始化 ...
        # 尝试初始化语音功能
        try:
            self.voice_manager = get_voice_manager()
            await self.voice_manager.initialize()
            self.voice_enabled = True
        except:
            self.voice_enabled = False

    # 新增语音方法
    async def process_voice_input(audio_data: bytes) -> str | None
    async def synthesize_speech(text: str) -> bytes
    async def voice_chat(message: str | bytes) -> dict  # 灵活支持文本或语音输入
```

## SOLID 原则应用

### 1. Single Responsibility Principle (SRP)

每个类只负责单一职责：

- **ChatAgent**: 对话管理和协调
- **VoiceManager**: 语音处理流程编排
- **FunASRImplementation**: ASR 具体实现
- **SileroVADImplementation**: VAD 具体实现
- **EdgeTTSImplementation**: TTS 具体实现

### 2. Open/Closed Principle (OCP)

通过接口实现对扩展开放，对修改封闭：

```python
# 可以轻松添加新的 ASR 实现
class WhisperASR(ASRInterface):
    async def transcribe(self, audio_data: bytes) -> str:
        # Whisper 实现
        pass

# 无需修改现有代码，只需替换配置
voice_manager = VoiceManager(
    asr=WhisperASR(),  # 替换实现
    vad=SileroVADImplementation(),
    tts=EdgeTTSImplementation()
)
```

### 3. Liskov Substitution Principle (LSP)

所有 ASR/VAD/TTS 实现都可以互相替换：

```python
# 任何实现 ASRInterface 的类都可以替换
asr: ASRInterface = FunASRImplementation()  # 或
asr: ASRInterface = WhisperASR()
```

### 4. Interface Segregation Principle (ISP)

接口最小化，各司其职：

- `ASRInterface`: 只定义语音识别相关方法
- `VADInterface`: 只定义语音检测相关方法
- `TTSInterface`: 只定义语音合成相关方法

### 5. Dependency Inversion Principle (DIP)

依赖抽象而非具体实现：

```python
# ChatAgent 依赖 VoiceManager（抽象），不依赖具体实现
class ChatAgent:
    def __init__(self):
        self.voice_manager: VoiceManager | None = None

    async def initialize(self):
        # 通过工厂函数获取实例（依赖注入）
        self.voice_manager = get_voice_manager()
```

## 技术实现细节

### 1. ASR（自动语音识别）

**实现**: FunASR + SenseVoice 模型

**特性**:
- 支持多语言：中文、英文、日语、韩语、粤语
- 支持长音频和流式处理
- 使用线程池避免阻塞事件循环

```python
async def initialize(self) -> None:
    loop = asyncio.get_event_loop()
    self._model = await loop.run_in_executor(
        None,
        lambda: AutoModel(model=str(self.model_dir), device=self.device)
    )
```

### 2. VAD（语音活动检测）

**实现**: Silero VAD

**功能**:
- 检测音频中是否包含语音
- 识别语音片段边界
- 过滤静音和噪音
- 可配置检测阈值

### 3. TTS（语音合成）

**实现**: Microsoft Edge TTS

**特性**:
- 230+ 神经语音
- 120+ 语言支持
- 支持流式合成
- 可调节语速、音量、音调

### 4. 资源管理

使用异步上下文管理器自动管理资源：

```python
class VoiceManager:
    async def __aenter__(self):
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.cleanup()
```

### 5. 配置管理

使用 Pydantic Settings + 环境变量：

```python
class VoiceSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="VOICE_",
        env_file=".env"
    )

    asr_enabled: bool = True
    asr_model_dir: Path = Path("models/funasr")
    tts_default_voice: str = "zh-CN-XiaoxiaoNeural"
```

## API 设计

### REST API

#### 1. 语音转录

```http
POST /api/v1/voice/transcribe
{
  "audio_base64": "...",
  "language": "zh",
  "use_vad": true
}
```

#### 2. 语音合成

```http
POST /api/v1/voice/synthesize
{
  "text": "你好，世界！",
  "voice": "zh-CN-XiaoxiaoNeural"
}
```

#### 3. 灵活对话（支持多种模式）

```http
POST /api/v1/voice/conversation
{
  "audio_base64": "...",
  "language": "zh",
  "synthesize_response": true  # false: 仅 ASR, true: ASR + TTS
}
```

**支持的模式**:
- `synthesize_response=false`: 语音输入 → 文本输出（ASR only）
- `synthesize_response=true`: 语音输入 → 语音输出（完整语音对话）

**注意**: 对于纯文本对话，请使用 `/api/v1/chat` 端点。

### WebSocket 实时对话

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/voice/ws');

// 发送音频
ws.send(audioBytes);

// 接收响应
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  // msg.type: "user_text" | "assistant_text" | "assistant_audio"
};
```

## 测试覆盖

### 单元测试

- `tests/test_voice/test_manager.py`: VoiceManager 单元测试
  - 初始化和清理
  - 上下文管理器
  - ASR/VAD/TTS 功能
  - 错误处理

### 集成测试

- `tests/test_api/test_voice.py`: API 端点集成测试
  - 所有 REST 端点
  - 错误场景（服务不可用）
  - 使用 Mock 避免依赖真实模型

### 测试命令

```bash
# 运行语音模块测试
uv run pytest tests/test_voice/ -v

# 运行 API 测试
uv run pytest tests/test_api/test_voice.py -v

# 带覆盖率
uv run pytest tests/test_voice/ --cov=app.voice --cov-report=html
```

## 依赖管理

新增依赖（已添加到 `pyproject.toml`）：

```toml
dependencies = [
    # ... 原有依赖 ...
    "funasr>=1.2.0",        # ASR
    "silero-vad>=5.1.2",    # VAD
    "edge-tts>=7.0.0",      # TTS
    "torch>=2.5.0",         # PyTorch
    "torchaudio>=2.5.0",    # Audio processing
    "numpy>=2.0.0",         # Numerical computing
    "websockets>=14.1",     # WebSocket support
]
```

## 环境配置

在 `.env` 文件中添加：

```bash
# ASR 配置
VOICE_ASR_ENABLED=true
VOICE_ASR_MODEL_DIR=models/funasr
VOICE_ASR_DEVICE=cpu

# VAD 配置
VOICE_VAD_ENABLED=true
VOICE_VAD_THRESHOLD=0.5

# TTS 配置
VOICE_TTS_ENABLED=true
VOICE_TTS_DEFAULT_VOICE=zh-CN-XiaoxiaoNeural

# 音频参数
VOICE_AUDIO_SAMPLE_RATE=16000
```

## 使用示例

### 前端集成

```javascript
// 文本对话
const response = await fetch('/api/v1/chat', {
  method: 'POST',
  body: JSON.stringify({ message: "你好" })
});

// 语音对话
const voiceResponse = await fetch('/api/v1/voice/conversation', {
  method: 'POST',
  body: JSON.stringify({
    audio_base64: audioData,
    synthesize_response: true
  })
});

const result = await voiceResponse.json();
// result.user_message: 识别的用户语音
// result.assistant_message: AI 回复文本
// result.assistant_audio: AI 回复语音（Base64）
```

### 后端使用

```python
from app.agents.chat_agent import ChatAgent

chat_agent = ChatAgent(settings)
await chat_agent.initialize()

# === 灵活的 voice_chat 方法 ===

# 模式 1: 语音输入 → 文本输出（ASR only）
result = await chat_agent.voice_chat(
    message=audio_bytes,  # bytes 类型
    synthesize_response=False
)
# result: {"user_text": "...", "assistant_text": "..."}

# 模式 2: 语音输入 → 语音输出（完整语音对话）
result = await chat_agent.voice_chat(
    message=audio_bytes,  # bytes 类型
    synthesize_response=True
)
# result: {"user_text": "...", "assistant_text": "...", "assistant_audio": b"..."}

# 模式 3: 文本输入 → 语音输出（TTS only）
result = await chat_agent.voice_chat(
    message="你好",  # str 类型
    synthesize_response=True
)
# result: {"user_text": "你好", "assistant_text": "...", "assistant_audio": b"..."}

# 模式 4: 文本输入 → 文本输出（纯文本对话）
# 注意：对于纯文本对话，推荐直接使用 execute() 方法
result = await chat_agent.voice_chat(
    message="你好",  # str 类型
    synthesize_response=False
)
# result: {"user_text": "你好", "assistant_text": "..."}

# === 分步处理（更细粒度控制）===

# 步骤 1: ASR - 语音识别
text = await chat_agent.process_voice_input(audio_bytes)

# 步骤 2: LLM - 对话处理
response_text, _, _ = await chat_agent.execute(text)

# 步骤 3: TTS - 语音合成
audio = await chat_agent.synthesize_speech(response_text)
```

## 性能考虑

### 1. 模型加载优化

使用线程池避免阻塞：

```python
self._model = await loop.run_in_executor(
    None,
    lambda: AutoModel(model=str(self.model_dir))
)
```

### 2. 资源复用

VoiceManager 使用单例模式：

```python
@lru_cache
def get_voice_manager_cached() -> VoiceManager:
    ...
```

### 3. 优雅降级

语音功能失败不影响核心功能：

```python
try:
    self.voice_manager = get_voice_manager()
    await self.voice_manager.initialize()
    self.voice_enabled = True
except:
    self.voice_enabled = False  # 继续提供文本功能
```

## 文档

1. **语音模块详细文档**: `docs/voice-module.md`
2. **集成架构说明**: `docs/voice-integration-summary.md`
3. **项目主文档更新**: `CLAUDE.md`
4. **语音模块 README**: `app/voice/README.md`

## 未来扩展方向

### 1. 更多语音引擎

- Whisper ASR（OpenAI）
- Azure TTS（Microsoft）
- Google Cloud Speech
- 讯飞语音

### 2. 实时流式处理

```python
async def voice_chat_stream(
    audio_stream: AsyncIterator[bytes]
) -> AsyncIterator[dict]:
    """流式语音对话"""
```

### 3. 多模态集成

```python
async def multimodal_chat(
    audio_data: bytes,
    image_data: bytes
) -> dict:
    """语音 + 图像多模态对话"""
```

### 4. 语音情感分析

```python
async def analyze_emotion(
    audio_data: bytes
) -> dict:
    """分析语音情感"""
```

## 总结

### 实现成果

✅ **完整的语音功能**: ASR、VAD、TTS 全流程
✅ **SOLID 原则**: 高内聚低耦合，易于扩展
✅ **架构清晰**: 模块独立，Agent 协调使用
✅ **用户友好**: 统一接口，灵活使用方式
✅ **生产就绪**: 错误处理、配置管理、测试覆盖
✅ **文档完善**: 详细的使用说明和示例代码

### 技术亮点

1. **异步优先**: 所有操作都是非阻塞的
2. **资源管理**: 上下文管理器自动清理资源
3. **配置驱动**: 所有配置通过环境变量管理
4. **优雅降级**: 语音功能失败不影响核心功能
5. **测试覆盖**: 完整的单元测试和集成测试

### 架构优势

1. **模块独立**: 语音模块可以在其他项目中重用
2. **易于扩展**: 通过接口轻松添加新的语音引擎
3. **统一接口**: 前端只需与 ChatAgent 交互
4. **功能解耦**: 文本和语音功能互不影响

这种设计为前端提供了灵活的交互方式，同时保持了后端代码的清晰性和可维护性。
