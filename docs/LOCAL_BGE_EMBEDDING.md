# 本地 BGE Embedding 使用指南

本文档介绍如何在 Jarvis 项目中使用本地 BGE embedding 模型,替代在线 API 调用。

## 🎯 优势

使用本地 BGE 模型相比 API 模式的优势:

- ✅ **完全免费**: 无需 API Key,无调用次数限制
- ✅ **数据隐私**: 数据不离开本地,完全私有化部署
- ✅ **低延迟**: 无网络开销,推理速度快 (~20ms/文本)
- ✅ **离线可用**: 无需网络连接即可运行
- ✅ **中文优化**: BGE 模型对中文支持极佳

## 📦 模型下载

### 方式 1: 从 ModelScope 下载 (推荐,国内快)

```bash
# 安装 modelscope 工具
pip install modelscope

# 下载 BGE-base-zh-v1.5 (中文模型,768 维向量)
modelscope download --model BAAI/bge-base-zh-v1.5 --local_dir models/bge

# 或下载 BGE-base-en-v1.5 (英文模型)
# modelscope download --model BAAI/bge-base-en-v1.5 --local_dir models/bge
```

### 方式 2: 从 HuggingFace 下载

```bash
# 使用 git lfs
git lfs install
git clone https://huggingface.co/BAAI/bge-base-zh-v1.5 models/bge
```

### 推荐模型

| 模型 | 向量维度 | 语言 | 模型大小 | 推荐场景 |
|------|---------|------|---------|---------|
| bge-base-zh-v1.5 | 768 | 中文 | ~400MB | 中文项目首选 ✅ |
| bge-base-en-v1.5 | 768 | 英文 | ~400MB | 英文项目 |
| bge-large-zh-v1.5 | 1024 | 中文 | ~1.3GB | 更高精度 |
| bge-small-zh-v1.5 | 512 | 中文 | ~100MB | 轻量快速 |

## ⚙️ 配置

### 1. 环境变量配置

在 `.env` 文件中添加:

```bash
# 选择 embedding 类型: local (本地) 或 api (在线 API)
MEMORY_V2_CONFIG__EMBEDDING_TYPE=local

# 本地 BGE 配置
MEMORY_V2_CONFIG__BGE_MODEL_PATH=models/bge
MEMORY_V2_CONFIG__BGE_DEVICE=cpu  # 或 cuda:0 (NVIDIA GPU), mps (Apple Silicon)
MEMORY_V2_CONFIG__BGE_NORMALIZE=true
MEMORY_V2_CONFIG__EMBEDDING_DIMENSIONS=768  # BGE-base 向量维度

# PostgreSQL 配置 (Memory V2 需要)
MEMORY_V2_CONFIG__POSTGRES_URL=postgresql://localhost:5432/jarvis
```

### 2. 数据库配置

**重要**: 切换 embedding 类型后,需要重建 PostgreSQL 表 (向量维度不同):

```bash
# 删除旧表 (如果存在)
psql jarvis -c "DROP TABLE IF EXISTS long_term_memories CASCADE;"
psql jarvis -c "DROP TABLE IF EXISTS memory_history CASCADE;"

# 应用会自动创建新表
```

## 🚀 使用方式

### 自动使用 (通过 Memory V2)

当配置 `EMBEDDING_TYPE=local` 后,Memory V2 会自动使用本地模型:

```python
from app.agents.chat_agent import ChatAgent
from app.config import get_settings

settings = get_settings()
agent = ChatAgent(settings)
await agent.initialize()

# Memory V2 自动使用本地 BGE embedding
response = await agent.execute("你好,我是张三")
```

### 手动使用

```python
from app.core.embeddings import LocalBGEEmbeddings

# 初始化本地 BGE 模型
embedder = LocalBGEEmbeddings(
    model_path="models/bge",
    device="cpu",  # 或 "cuda:0" (NVIDIA GPU), "mps" (Apple Silicon)
    normalize_embeddings=True,
    use_fp16=False,  # GPU/MPS 上可启用 FP16 加速
)

# 单个文本 embedding
text = "这是一个测试句子"
embedding = await embedder.embed(text)
print(f"向量维度: {len(embedding)}")  # 768

# 批量 embedding (更高效)
texts = ["句子1", "句子2", "句子3"]
embeddings = await embedder.embed_batch(texts)
print(f"生成了 {len(embeddings)} 个向量")
```

## 🔬 性能对比

基于测试结果 (`tests/test_local_bge_embedding.py`):

| 指标 | 本地 BGE (CPU) | 本地 BGE (CUDA) | 本地 BGE (MPS) | API 模式 |
|------|---------------|----------------|---------------|---------|
| 单个文本延迟 | ~98ms | ~20ms | ~30ms | ~200ms |
| 批量 (10个) | ~211ms | ~50ms | ~80ms | ~500ms |
| 向量维度 | 768 | 768 | 768 | 1536 |
| 成本 | 免费 | 免费 | 免费 | 付费 |
| 设备 | 通用 CPU | NVIDIA GPU | Apple Silicon | 云端 API |

**结论**: 本地模型在 CPU 上已经有不错的性能，CUDA/MPS 加速后延迟更低。Apple Silicon 用户可使用 MPS 获得接近 GPU 的性能。

## 🧪 测试

运行测试验证功能:

```bash
# 运行完整测试套件
uv run python tests/test_local_bge_embedding.py

# 测试项目:
# ✅ 单个文本 embedding
# ✅ 批量 embedding
# ✅ 语义相似度计算
# ✅ 性能基准测试
```

## 🔄 切换模式

### 从 API 切换到本地

1. 下载 BGE 模型到 `models/bge`
2. 修改 `.env`: `EMBEDDING_TYPE=local`
3. 重建数据库表 (向量维度改变)
4. 重启应用

### 从本地切换到 API

1. 修改 `.env`: `EMBEDDING_TYPE=api`
2. 配置 API Key (OpenAI/DeepSeek/DashScope)
3. 重建数据库表 (向量维度改变)
4. 重启应用

## ⚠️ 注意事项

1. **向量维度**: BGE 模型 768 维,API 模型通常 1536 维,切换时必须重建表
2. **设备选择**:
   - CPU: 适合小规模,无需 GPU
   - CUDA: NVIDIA GPU,大规模使用推荐
   - MPS: Apple Silicon (M1/M2/M3) GPU 加速
3. **自动设备选择**: 优先级 CUDA > MPS > CPU
4. **FP16 加速**: GPU/MPS 均支持,可提升 2-3x 速度
5. **模型大小**: base 版本 ~400MB,启动时加载到内存
6. **查询前缀**: 检索场景可添加前缀提升效果 (默认不使用)

## 📚 参考资源

- [FlagEmbedding 官方文档](https://github.com/FlagOpen/FlagEmbedding)
- [BGE 模型 ModelScope](https://www.modelscope.cn/models/BAAI/bge-base-zh-v1.5)
- [BGE 模型 HuggingFace](https://huggingface.co/BAAI/bge-base-zh-v1.5)
- [MTEB 中文排行榜](https://huggingface.co/spaces/mteb/leaderboard)

## 🆘 常见问题

### Q1: 模型加载失败

```
FileNotFoundError: BGE model not found at models/bge
```

**解决**: 确认模型已下载到正确路径,检查文件完整性。

### Q2: 内存不足

```
RuntimeError: CUDA out of memory
```

**解决**:
- 使用 CPU: `BGE_DEVICE=cpu`
- 减小批量大小: `batch_size=8`
- 使用 small 模型替代 base

### Q3: 向量维度不匹配

```
ERROR: dimension mismatch in vector column
```

**解决**: 重建数据库表 (见上文"数据库配置")。

### Q4: GPU 不可用

```
WARNING: FP16 only works on GPU/MPS, falling back to FP32 on CPU
```

**解决**: 这是正常提示,CPU 会自动使用 FP32。

### Q5: Apple Silicon MPS 加速

**问题**: 如何在 MacBook (M1/M2/M3) 上启用 GPU 加速？

**解决**:
- 系统会自动检测并启用 MPS (Metal Performance Shaders)
- 日志会显示: `MPS (Apple Silicon GPU) detected, using MPS acceleration`
- 或手动指定: `MEMORY_V2_CONFIG__BGE_DEVICE=mps`
- 可选启用 FP16: `use_fp16=True` 进一步提升性能
