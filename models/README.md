# AI Models Directory

本目录用于存放 Jarvis AI Assistant 所需的各种 AI 模型文件。

## 📦 目录结构

```
models/
├── funasr/           # FunASR 语音识别模型
├── silero/           # Silero VAD 语音检测模型
├── kokoro/           # Kokoro TTS 语音合成模型
│   ├── voices/       # 语音库文件
│   └── *.pth         # 模型权重文件
└── embeddings/       # 文本嵌入模型 (如需本地部署)
```

## 🚀 模型下载

### 1. FunASR (语音识别)

FunASR 是阿里巴巴开源的语音识别模型。

**官方仓库**: https://github.com/alibaba-damo-academy/FunASR

**下载方式**:
```bash
# 使用 ModelScope 下载 (推荐)
pip install modelscope

python -c "
from modelscope.hub.snapshot_download import snapshot_download
model_dir = snapshot_download('iic/speech_paraformer-large_asr_nat-zh-cn-16k-common-vocab8404-pytorch')
print(f'模型已下载到: {model_dir}')
"
```

**配置**:
在 `.env` 文件中设置:
```env
VOICE__ASR_ENABLED=true
VOICE__ASR_MODEL_DIR=models/funasr
VOICE__ASR_DEVICE=cpu  # 或 cuda
```

### 2. Silero VAD (语音活动检测)

Silero VAD 用于检测音频中是否包含语音。

**官方仓库**: https://github.com/snakers4/silero-vad

**下载方式**:
```bash
# 模型会在首次使用时自动下载
# 也可以手动下载:
mkdir -p models/silero
cd models/silero
wget https://github.com/snakers4/silero-vad/raw/master/src/silero_vad/data/silero_vad.onnx
```

**配置**:
```env
VOICE__VAD_ENABLED=true
VOICE__VAD_THRESHOLD=0.5
```

### 3. Kokoro TTS (本地语音合成)

Kokoro TTS 是高质量的本地文本转语音模型。

**官方仓库**: https://huggingface.co/hexgrad/Kokoro-82M

**下载方式**:
```bash
# 创建目录
mkdir -p models/kokoro/voices

# 下载模型文件
cd models/kokoro
# 从 Hugging Face 下载:
# https://huggingface.co/hexgrad/Kokoro-82M/tree/main

# 或使用 huggingface_hub:
pip install huggingface_hub
python -c "
from huggingface_hub import snapshot_download
snapshot_download('hexgrad/Kokoro-82M', local_dir='.')
"
```

**配置**:
```env
VOICE__TTS_ENABLED=true
VOICE__TTS_ENGINE=kokoro
VOICE__KOKORO_MODEL_PATH=models/kokoro/kokoro-v1_1-zh.pth
VOICE__KOKORO_VOICES_PATH=models/kokoro/voices
VOICE__KOKORO_DEFAULT_VOICE=af
```

### 4. Edge TTS (云端语音合成)

Edge TTS 使用微软的云端 TTS 服务,**无需下载模型**。

**配置**:
```env
VOICE__TTS_ENABLED=true
VOICE__TTS_ENGINE=edge  # 默认
VOICE__TTS_DEFAULT_VOICE=zh-CN-XiaoxiaoNeural
```

**可用语音**:
- `zh-CN-XiaoxiaoNeural` - 晓晓 (女声)
- `zh-CN-YunxiNeural` - 云希 (男声)
- `zh-CN-YunyangNeural` - 云扬 (男声)
- 更多语音请参考: https://speech.microsoft.com/portal/voicegallery

## 📊 模型大小参考

| 模型 | 大小 | 用途 | 部署方式 |
|------|------|------|----------|
| FunASR Paraformer | ~200MB | 语音识别 | 本地 |
| Silero VAD | ~2MB | 语音检测 | 本地 |
| Kokoro TTS | ~330MB | 语音合成 | 本地 |
| Edge TTS | 0 | 语音合成 | 云端 |

## ⚙️ 硬件要求

### CPU 部署 (默认)
- **内存**: 至少 4GB 可用内存
- **存储**: 至少 1GB 可用空间
- **性能**: FunASR 推理时间 ~1-2 秒/音频

### GPU 部署 (推荐)
- **显卡**: NVIDIA GPU with CUDA support
- **显存**: 至少 2GB 显存
- **性能**: FunASR 推理时间 ~0.1-0.3 秒/音频

**启用 GPU**:
```env
VOICE__ASR_DEVICE=cuda  # 或 cuda:0
```

## 🔍 模型验证

下载模型后,可以运行以下命令验证:

```bash
# 运行语音模块测试
uv run pytest tests/test_voice/ -v

# 启动应用并查看日志
uvicorn app.main:app --reload
# 检查日志中的 "Voice Manager created" 消息
```

## 📝 注意事项

1. **模型文件不会被 Git 追踪**: `.gitignore` 已配置忽略所有模型文件
2. **首次使用需要下载**: 某些模型在首次使用时会自动下载
3. **网络要求**: ModelScope 和 Hugging Face 在国内可能需要代理
4. **许可证**: 请遵守各模型的开源许可证
5. **商业使用**: 部分模型可能有商业使用限制,请查阅官方文档

## 🆘 常见问题

### Q: ModelScope 下载速度慢?
**A**: 可以设置镜像源:
```bash
export MODELSCOPE_CACHE=~/.cache/modelscope
export MODELSCOPE_HUB_MIRROR=https://www.modelscope.cn
```

### Q: GPU 内存不足?
**A**: 可以降低 batch size:
```env
VOICE__ASR_BATCH_SIZE_S=150  # 默认 300
```

### Q: Edge TTS 无法连接?
**A**: 检查网络连接,或切换到本地 Kokoro TTS:
```env
VOICE__TTS_ENGINE=kokoro
```

## 📚 参考资源

- **FunASR 文档**: https://github.com/alibaba-damo-academy/FunASR/blob/main/README_zh.md
- **Silero VAD 文档**: https://github.com/snakers4/silero-vad
- **Kokoro TTS**: https://huggingface.co/hexgrad/Kokoro-82M
- **Edge TTS**: https://github.com/rany2/edge-tts
- **ModelScope**: https://modelscope.cn/
- **Hugging Face**: https://huggingface.co/

---

如有问题,请参考主项目 README 或提交 Issue。
