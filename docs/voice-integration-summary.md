# 语音功能集成总结

## 设计理念

语音功能被设计为 **ChatAgent 的技能扩展**，而不是独立的 Agent。这样的设计基于以下考虑：

1. **用户需求**: 前端需要支持语音输入和输出，是对现有对话功能的增强
2. **架构一致性**: 避免创建独立的 Voice Agent，保持统一的 Agent 入口
3. **代码复用**: ChatAgent 已有的记忆管理、LLM 调用等功能可直接用于语音对话
4. **简化集成**: 前端只需要调用同一个 Agent 的不同方法

## 架构设计

### 模块化设计

```
app/
├── agents/
│   ├── chat_agent.py          # ChatAgent（集成语音功能）
│   └── base.py                # BaseAgent 抽象基类
├── voice/                     # 语音模块（独立、可重用）
│   ├── interfaces/            # 抽象接口层
│   ├── implementations/       # 具体实现层
│   ├── manager.py            # VoiceManager 协调器
│   └── config.py             # 配置管理
└── api/v1/
    ├── chat.py               # 文本聊天 API
    └── voice.py              # 语音相关 API
```

### ChatAgent 集成

ChatAgent 现在包含以下语音相关功能：

```python
class ChatAgent(BaseAgent):
    """聊天 Agent，支持文本和语音交互."""

    def __init__(self, settings: Settings):
        # ... 原有初始化 ...
        self.voice_manager: VoiceManager | None = None
        self.voice_enabled = False

    async def initialize(self):
        # ... 原有初始化 ...
        # 初始化语音功能（可选）
        try:
            self.voice_manager = get_voice_manager()
            await self.voice_manager.initialize()
            self.voice_enabled = True
        except:
            self.voice_enabled = False

    # 语音功能扩展方法

    async def process_voice_input(
        self, audio_data: bytes, language: str | None = None
    ) -> str | None:
        """语音识别（ASR）"""

    async def synthesize_speech(
        self, text: str, voice: str | None = None
    ) -> bytes:
        """语音合成（TTS）"""

    async def voice_chat(
        self, audio_data: bytes, language: str | None = None,
        synthesize_response: bool = True
    ) -> dict[str, str | bytes]:
        """完整的语音对话流程（ASR → LLM → TTS）"""
```

## API 使用

### 文本对话（原有功能）

```http
POST /api/v1/chat
{
  "message": "你好",
  "stream": false
}
```

### 语音对话（新增功能）

```http
POST /api/v1/voice/conversation
{
  "audio_base64": "base64_encoded_audio",
  "language": "zh",
  "synthesize_response": true
}
```

响应:
```json
{
  "user_message": "你好",
  "assistant_message": "你好！有什么我可以帮助你的吗？",
  "audio_base64": "base64_encoded_response_audio",
  "duration_ms": 500
}
```

### WebSocket 实时语音对话

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/voice/ws');

// 发送音频数据
ws.send(audioDataBytes);

// 接收响应
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  // message.type: "user_text" | "assistant_text" | "assistant_audio"
};
```

## SOLID 原则应用

### 1. 单一职责原则 (SRP)

**ChatAgent**: 负责对话管理和协调
- 对话历史管理
- LLM 调用协调
- 记忆系统集成（Memory V2）
- 语音功能协调（通过 VoiceManager）

**VoiceManager**: 负责语音处理协调
- ASR/VAD/TTS 组件管理
- 语音处理流程编排

**具体实现类**: 各自负责单一功能
- FunASRImplementation: ASR 实现
- SileroVADImplementation: VAD 实现
- EdgeTTSImplementation: TTS 实现

### 2. 开闭原则 (OCP)

通过接口实现扩展：

```python
# 可以轻松添加新的 ASR 实现
class WhisperASR(ASRInterface):
    async def transcribe(self, audio_data: bytes) -> str:
        # Whisper 实现
        pass

# 在配置中切换
voice_manager = VoiceManager(
    asr=WhisperASR(),  # 替换为新实现
    vad=SileroVADImplementation(),
    tts=EdgeTTSImplementation()
)
```

### 3. 依赖倒置原则 (DIP)

ChatAgent 依赖于 VoiceManager 抽象，而不是具体实现：

```python
class ChatAgent:
    def __init__(self):
        # 依赖注入 VoiceManager
        self.voice_manager: VoiceManager | None = None

    async def initialize(self):
        # 通过工厂函数获取实例
        self.voice_manager = get_voice_manager()
```

## 优势

### 1. 统一的用户接口

前端只需要与一个 Agent 交互：

```python
# 文本对话
response = await chat_agent.execute("你好")

# 语音对话
result = await chat_agent.voice_chat(audio_data)
```

### 2. 功能解耦

语音模块完全独立：
- 可以单独测试
- 可以在其他项目中重用
- 可以独立升级替换

### 3. 优雅降级

语音功能不可用时，不影响文本对话：

```python
if not chat_agent.voice_enabled:
    # 只使用文本功能
    response = await chat_agent.execute(message)
else:
    # 使用语音功能
    result = await chat_agent.voice_chat(audio_data)
```

### 4. 统一的记忆管理

语音对话和文本对话共享同一套记忆系统：
- 对话历史统一管理
- Memory V2 自动提取事实
- 上下文连贯性

### 5. 前端友好

前端可以灵活选择交互方式：

```javascript
// 文本输入
await fetch('/api/v1/chat', {
  method: 'POST',
  body: JSON.stringify({ message: "你好" })
});

// 语音输入（自动转文本）
await fetch('/api/v1/voice/conversation', {
  method: 'POST',
  body: JSON.stringify({
    audio_base64: audioData,
    synthesize_response: true  // 可选语音输出
  })
});

// 实时语音
const ws = new WebSocket('/api/v1/voice/ws');
ws.send(audioData);
```

## 技术特性

### 1. 异步优先

所有操作都是异步的，避免阻塞：

```python
# 非阻塞语音识别
text = await chat_agent.process_voice_input(audio_data)

# 非阻塞语音合成
audio = await chat_agent.synthesize_speech(text)
```

### 2. 资源管理

使用上下文管理器自动管理资源：

```python
async with voice_manager:
    # 自动初始化
    text = await voice_manager.transcribe_audio(audio)
    # 自动清理
```

### 3. 错误处理

分层的异常体系：

```python
try:
    result = await chat_agent.voice_chat(audio_data)
except AgentExecutionError as e:
    # 处理 Agent 级别错误
    pass
except VoiceException as e:
    # 处理语音处理错误
    pass
```

### 4. 配置驱动

所有配置通过环境变量管理：

```bash
# 启用/禁用语音功能
VOICE_ASR_ENABLED=true
VOICE_TTS_ENABLED=true

# 配置模型路径
VOICE_ASR_MODEL_DIR=models/funasr

# 配置 TTS 语音
VOICE_TTS_DEFAULT_VOICE=zh-CN-XiaoxiaoNeural
```

## 未来扩展

### 1. 更多语音引擎

可以轻松添加新的语音引擎：
- Whisper ASR
- Azure TTS
- Google Cloud Speech
- 讯飞语音

### 2. 实时流式处理

```python
async def voice_chat_stream(
    self, audio_stream: AsyncIterator[bytes]
) -> AsyncIterator[dict]:
    """流式语音对话"""
    async for audio_chunk in audio_stream:
        # 实时处理
        yield result
```

### 3. 多模态集成

未来可以集成视觉功能：

```python
async def multimodal_chat(
    self,
    audio_data: bytes,
    image_data: bytes,
) -> dict:
    """多模态对话（语音 + 图像）"""
```

## 总结

语音功能作为 ChatAgent 的技能扩展，实现了：

✅ **架构清晰**: 语音模块独立，Agent 协调使用
✅ **SOLID 原则**: 高内聚低耦合，易于扩展
✅ **用户友好**: 统一接口，灵活使用
✅ **功能完整**: ASR、VAD、TTS 完整流程
✅ **生产就绪**: 错误处理、配置管理、测试覆盖

这种设计为前端提供了灵活的交互方式，同时保持了后端代码的清晰性和可维护性。
