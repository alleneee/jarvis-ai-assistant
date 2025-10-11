# Voice Module - 语音模块

基于 bailing 项目架构设计的 SOLID 原则语音处理模块。

## 快速开始

### 安装

```bash
uv pip install -e .
```

### 配置

在 `.env` 文件中添加:

```bash
VOICE_ASR_MODEL_DIR=models/SenseVoiceSmall
VOICE_ASR_DEVICE=cpu
VOICE_TTS_DEFAULT_VOICE=zh-CN-XiaoxiaoNeural
```

### 基础用法

```python
from app.voice.deps import get_voice_manager

voice_manager = get_voice_manager()

async with voice_manager:
    # ASR - 语音识别
    text = await voice_manager.transcribe_audio(audio_bytes, language="zh")

    # TTS - 语音合成
    audio = await voice_manager.synthesize_speech("你好，世界！")

    # VAD - 语音检测
    has_speech = await voice_manager.detect_speech(audio_chunk)
```

## 架构设计

```
voice/
├── interfaces/          # 抽象接口层
│   ├── asr.py          # ASR 接口
│   ├── vad.py          # VAD 接口
│   └── tts.py          # TTS 接口
├── implementations/     # 具体实现层
│   ├── funasr_impl.py  # FunASR
│   ├── silero_vad_impl.py # Silero VAD
│   └── edge_tts_impl.py   # Edge TTS
├── manager.py          # VoiceManager 协调器
├── config.py           # 配置管理
└── deps.py             # 依赖注入
```

## API 端点

- `POST /api/v1/voice/transcribe` - 语音转录
- `POST /api/v1/voice/synthesize` - 语音合成
- `POST /api/v1/voice/conversation` - 完整对话流程
- `POST /api/v1/voice/vad` - 语音活动检测
- `GET /api/v1/voice/info` - 功能信息
- `WebSocket /api/v1/voice/ws` - 实时语音对话

## 详细文档

完整文档请查看: [docs/voice-module.md](../../docs/voice-module.md)

## SOLID 原则应用

- **S**ingle Responsibility: 每个类只负责单一功能
- **O**pen/Closed: 通过接口实现开闭原则
- **L**iskov Substitution: 所有实现可互相替换
- **I**nterface Segregation: 接口最小化
- **D**ependency Inversion: 依赖抽象而非具体实现

## 测试

```bash
uv run pytest tests/test_voice/ -v
```
