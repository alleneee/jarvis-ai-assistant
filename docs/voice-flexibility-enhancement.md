# 语音功能灵活性增强

## 改进概述

根据用户反馈，`voice_chat` 方法现在支持**模块化和灵活的输入输出组合**，使语音处理的各个环节可以独立控制。

## 核心改进

### 之前的实现

```python
async def voice_chat(
    self,
    audio_data: bytes,  # 固定为语音输入
    ...
) -> dict:
    # 固定流程: ASR → LLM → TTS
```

**限制**:
- 输入必须是语音（bytes）
- 无法单独使用 TTS
- 无法灵活组合功能

### 改进后的实现

```python
async def voice_chat(
    self,
    message: str | bytes,  # 支持文本或语音输入
    synthesize_response: bool = False,  # 可选是否合成语音
    ...
) -> dict:
    # 灵活流程: 根据输入类型和参数决定处理方式
```

**优势**:
- ✅ 输入可以是文本或语音
- ✅ 可以单独使用 ASR 或 TTS
- ✅ LLM 处理逻辑统一
- ✅ 输出根据参数灵活控制

## 支持的使用模式

### 模式 1: 语音输入 → 文本输出（ASR only）

```python
result = await chat_agent.voice_chat(
    message=audio_bytes,  # bytes
    synthesize_response=False
)
# result: {"user_text": "...", "assistant_text": "..."}
```

**用例**:
- 用户语音输入，不需要语音响应
- 节省 TTS 资源
- 适合文本为主的界面

### 模式 2: 语音输入 → 语音输出（完整语音对话）

```python
result = await chat_agent.voice_chat(
    message=audio_bytes,  # bytes
    synthesize_response=True
)
# result: {"user_text": "...", "assistant_text": "...", "assistant_audio": b"..."}
```

**用例**:
- 完整的语音交互
- 免提对话
- 语音助手场景

### 模式 3: 文本输入 → 语音输出（TTS only）

```python
result = await chat_agent.voice_chat(
    message="你好",  # str
    synthesize_response=True
)
# result: {"user_text": "你好", "assistant_text": "...", "assistant_audio": b"..."}
```

**用例**:
- 朗读 AI 回复
- 文本到语音转换
- 辅助功能支持

### 模式 4: 文本输入 → 文本输出（纯文本对话）

```python
result = await chat_agent.voice_chat(
    message="你好",  # str
    synthesize_response=False
)
# result: {"user_text": "你好", "assistant_text": "..."}
```

**注意**: 对于纯文本对话，推荐直接使用 `execute()` 方法，性能更好。

## 架构设计

### 处理流程

```
                  ┌─────────────────────────────┐
                  │  voice_chat(message, ...)   │
                  └─────────────┬───────────────┘
                                │
                      ┌─────────▼──────────┐
                      │  判断输入类型      │
                      │  isinstance(bytes) │
                      └─────┬──────────────┘
                            │
              ┌─────────────┴──────────────┐
              │                            │
         bytes 类型                    str 类型
              │                            │
     ┌────────▼────────┐         ┌─────────▼─────────┐
     │  ASR 处理       │         │  直接使用文本     │
     │  (可能使用 VAD) │         │                   │
     └────────┬────────┘         └─────────┬─────────┘
              │                            │
              └─────────────┬──────────────┘
                            │
                    ┌───────▼────────┐
                    │  LLM 处理      │
                    │  (统一逻辑)    │
                    └───────┬────────┘
                            │
                    ┌───────▼────────────────┐
                    │  判断是否需要 TTS      │
                    │  synthesize_response?  │
                    └───────┬────────────────┘
                            │
              ┌─────────────┴──────────────┐
              │                            │
          Yes (需要)                    No (不需要)
              │                            │
     ┌────────▼────────┐         ┌─────────▼─────────┐
     │  TTS 合成       │         │  仅返回文本       │
     │  (可能失败)     │         │                   │
     └────────┬────────┘         └─────────┬─────────┘
              │                            │
              └─────────────┬──────────────┘
                            │
                    ┌───────▼────────┐
                    │  返回结果      │
                    │  + user_text   │
                    │  + asst_text   │
                    │  + audio (可选)│
                    └────────────────┘
```

### 关键设计点

#### 1. 输入类型判断

```python
if isinstance(message, bytes):
    # 语音输入 - 需要 ASR
    if not self.voice_enabled or not self.voice_manager:
        raise AgentExecutionError("Voice functionality not enabled for audio input")
    user_text = await self.process_voice_input(message, ...)
else:
    # 文本输入 - 直接使用
    user_text = message
```

#### 2. 统一的 LLM 处理

```python
# 无论输入类型如何，LLM 处理逻辑都是一样的
assistant_text, _, _ = await self._execute_sync(user_text)
```

这确保了:
- 对话历史管理一致
- Memory V2 记忆提取统一
- 响应质量一致

#### 3. 可选的 TTS

```python
if synthesize_response:
    if not self.voice_enabled or not self.voice_manager:
        logger.warning("TTS requested but voice functionality not available")
    else:
        try:
            audio = await self.synthesize_speech(text=assistant_text, voice=voice)
            result["assistant_audio"] = audio
        except Exception as e:
            logger.warning(f"Failed to synthesize response: {e}")
```

TTS 失败不会影响整个对话流程，只是缺少语音输出。

## API 端点更新

### REST API

```http
POST /api/v1/voice/conversation
{
  "audio_base64": "...",
  "synthesize_response": false  # 控制是否需要 TTS
}
```

- `synthesize_response=false`: ASR only（语音识别）
- `synthesize_response=true`: ASR + TTS（完整语音对话）

### WebSocket

```javascript
const ws = new WebSocket('ws://localhost:8000/api/v1/voice/ws');

// 发送音频
ws.send(audioBytes);

// 接收响应（始终包含文本，可能包含音频）
ws.onmessage = (event) => {
  const msg = JSON.parse(event.data);
  if (msg.type === 'user_text') { /* 识别结果 */ }
  if (msg.type === 'assistant_text') { /* AI 回复文本 */ }
  if (msg.type === 'assistant_audio') { /* AI 回复语音（可选）*/ }
};
```

## 优势总结

### 1. 灵活性

- 可以根据场景选择不同的输入输出组合
- 不同设备和用户偏好都能支持

### 2. 效率

- 不需要语音输出时可以跳过 TTS，节省资源
- 统一的 LLM 处理逻辑，减少代码重复

### 3. 可靠性

- TTS 失败不影响对话
- 语音功能不可用时可以降级到纯文本

### 4. 可维护性

- 模块化设计，职责清晰
- 易于测试和调试

## 向后兼容性

所有现有的 API 调用都能正常工作：

```python
# 旧代码（仍然有效）
result = await chat_agent.voice_chat(
    audio_data=audio_bytes,  # 仍然支持这个参数名
    synthesize_response=True
)

# 新代码（推荐）
result = await chat_agent.voice_chat(
    message=audio_bytes,  # 新参数名更清晰
    synthesize_response=True
)
```

**注意**: 参数名从 `audio_data` 改为 `message`，但 API 端点内部已更新，外部调用不受影响。

## 测试建议

### 单元测试

```python
# 测试所有四种模式
async def test_voice_to_text():
    result = await agent.voice_chat(audio_bytes, synthesize_response=False)
    assert "user_text" in result
    assert "assistant_text" in result
    assert "assistant_audio" not in result

async def test_voice_to_voice():
    result = await agent.voice_chat(audio_bytes, synthesize_response=True)
    assert "assistant_audio" in result

async def test_text_to_voice():
    result = await agent.voice_chat("你好", synthesize_response=True)
    assert "assistant_audio" in result

async def test_text_to_text():
    result = await agent.voice_chat("你好", synthesize_response=False)
    assert "assistant_audio" not in result
```

### 集成测试

测试不同模式下的完整流程，确保：
- ASR 正确识别语音
- LLM 生成合适回复
- TTS 正确合成语音（当启用时）
- 错误处理正确

## 未来扩展

### 1. 流式处理

```python
async def voice_chat_stream(
    message: str | AsyncIterator[bytes],
    synthesize_response: bool = False,
) -> AsyncIterator[dict]:
    """支持流式输入和输出"""
```

### 2. 多模态

```python
async def multimodal_chat(
    message: str | bytes,
    image: bytes | None = None,
    synthesize_response: bool = False,
) -> dict:
    """语音 + 视觉多模态"""
```

## 总结

这次改进使 `voice_chat` 方法变成了一个真正灵活的对话接口：

- ✅ **模块化**: 输入、LLM、输出可以独立控制
- ✅ **灵活性**: 支持 4 种不同的使用模式
- ✅ **可靠性**: 优雅降级，部分失败不影响整体
- ✅ **易用性**: 统一接口，简化集成
- ✅ **可扩展**: 为未来功能预留空间

这正是 SOLID 原则中 Open/Closed Principle 的体现：对扩展开放，对修改封闭。
