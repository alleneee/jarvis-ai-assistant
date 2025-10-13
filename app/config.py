"""应用统一配置管理模块.

整合了以下配置:
- 主应用配置
- 记忆管理配置 (Memory & Memory V2)
- 语音模块配置 (Voice)
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class MemoryConfig(BaseModel):
    """简单记忆管理配置 (对话历史)."""

    # 存储类型
    store_type: str = Field(
        default="memory",
        description="存储类型: memory (内存模式), sqlite (持久化)",
    )

    # SQLite 配置
    db_path: str = Field(
        default=".data/chat_history.db",
        description="SQLite 数据库路径 (仅 store_type=sqlite 时有效)",
    )

    # 内存配置
    max_history_length: int = Field(
        default=10,
        ge=1,
        le=100,
        description="内存中保留的最大历史轮数",
    )

    # 会话配置
    session_id: str | None = Field(
        default=None,
        description="会话 ID (未指定时自动生成)",
    )

    user_id: str | None = Field(
        default=None,
        description="用户 ID (可选)",
    )

    # 自动清理
    auto_cleanup_days: int = Field(
        default=30,
        ge=1,
        description="自动清理 N 天前的历史记录",
    )


class MemoryV2Config(BaseModel):
    """Memory V2 配置 (智能记忆系统 + LLM 事实抽取)."""

    # 短期记忆配置
    short_term_type: str = Field(
        default="memory",
        description="短期记忆类型: memory (内存), redis (Redis)",
    )
    short_term_max_messages: int = Field(
        default=20,
        ge=5,
        le=100,
        description="短期记忆保留的最大消息数",
    )

    # Redis 配置 (当 short_term_type='redis' 时使用)
    redis_url: str | None = Field(
        default=None,
        description="Redis 连接 URL (例如: redis://localhost:6379/0)",
    )
    redis_ttl: int = Field(
        default=3600,
        ge=60,
        description="Redis 消息 TTL (秒)",
    )

    # 长期记忆配置
    postgres_url: str = Field(
        default="postgresql://localhost:5432/jarvis",
        description="PostgreSQL 连接 URL (需要安装 pgvector 扩展)",
    )

    # Embedding 配置
    embedding_type: str = Field(
        default="api",
        description="Embedding 类型: api (LiteLLM/DashScope), local (本地 BGE 模型)",
    )
    embedding_model: str = Field(
        default="text-embedding-3-small",
        description="Embedding 模型名称 (API 模式使用)",
    )
    embedding_dimensions: int = Field(
        default=1536,
        description="Embedding 向量维度 (API: 1536, BGE: 768)",
    )

    # 本地 BGE 配置
    bge_model_path: str = Field(
        default="models/bge",
        description="本地 BGE 模型路径",
    )
    bge_device: str | None = Field(
        default=None,
        description="BGE 推理设备 (None=自动, cpu, cuda:0)",
    )
    bge_normalize: bool = Field(
        default=True,
        description="是否归一化 BGE 向量 (推荐 True)",
    )

    # 事实抽取配置
    enable_fact_extraction: bool = Field(
        default=True,
        description="是否启用 LLM 事实抽取 (提取到长期记忆)",
    )
    extraction_threshold: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="记忆相似度阈值,超过则考虑更新而非新增",
    )
    max_facts_per_conversation: int = Field(
        default=10,
        ge=1,
        le=50,
        description="每次对话最多提取的事实数量",
    )

    # 长期记忆检索配置
    long_term_search_limit: int = Field(
        default=5,
        ge=1,
        le=20,
        description="长期记忆检索时返回的最大结果数",
    )

    # 表名配置
    long_term_table: str = Field(
        default="long_term_memories",
        description="长期记忆表名",
    )
    history_table: str = Field(
        default="memory_history",
        description="记忆历史表名",
    )


class VoiceConfig(BaseModel):
    """语音模块配置 (ASR + VAD + TTS).

    所有配置项都可以通过环境变量覆盖,使用 VOICE_ 前缀.
    例如: VOICE_ASR_ENABLED, VOICE_TTS_ENGINE
    """

    # ASR 配置 (FunASR 官方推荐参数)
    asr_enabled: bool = Field(default=True, description="是否启用 ASR 功能")
    asr_model_dir: Path = Field(
        default=Path("models/funasr"),
        description="FunASR 模型目录路径",
    )
    asr_device: str = Field(
        default="cpu",
        description="ASR 推理设备 (cpu, cuda:0, mps, 或 auto=自动选择)",
    )
    asr_vad_max_single_segment_time: int = Field(
        default=30000,
        description="VAD 单个语音段最大时长 (毫秒)",
    )
    asr_batch_size_s: int = Field(
        default=60,
        description="长音频批处理大小 (秒)",
    )
    asr_merge_vad: bool = Field(
        default=True,
        description="是否合并 VAD 分段",
    )
    asr_merge_length_s: int = Field(
        default=15,
        description="合并分段的长度阈值 (秒)",
    )

    # VAD 配置
    vad_enabled: bool = Field(default=True, description="是否启用 VAD 功能")
    vad_threshold: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="VAD 语音检测阈值",
    )
    vad_min_silence_ms: int = Field(
        default=300,
        description="分割语音的最小静音时长 (毫秒)",
    )
    vad_speech_pad_ms: int = Field(
        default=30,
        description="语音段落的填充时间 (毫秒)",
    )

    # TTS 配置
    tts_enabled: bool = Field(default=True, description="是否启用 TTS 功能")
    tts_engine: str = Field(
        default="edge",
        description="TTS 引擎: 'edge' (云端) 或 'kokoro' (本地)",
    )
    tts_default_voice: str = Field(
        default="zh-CN-XiaoxiaoNeural",
        description="默认 TTS 语音 (Edge TTS 格式)",
    )
    tts_rate: str = Field(
        default="+0%",
        description="语速调整 (Edge TTS)",
    )
    tts_volume: str = Field(
        default="+0%",
        description="音量调整 (Edge TTS)",
    )
    tts_pitch: str = Field(
        default="+0Hz",
        description="音调调整 (Edge TTS)",
    )

    # Kokoro TTS 配置
    kokoro_model_path: Path = Field(
        default=Path("models/kokoro/kokoro-v1_1-zh.pth"),
        description="Kokoro 模型文件路径",
    )
    kokoro_voices_path: Path | None = Field(
        default=None,
        description="Kokoro 语音目录路径 (默认: model_path/voices)",
    )
    kokoro_default_voice: str = Field(
        default="af_bella",
        description="默认 Kokoro 语音标识",
    )
    kokoro_speed: float = Field(
        default=1.0,
        ge=0.5,
        le=2.0,
        description="默认 Kokoro 语速",
    )
    kokoro_device: str = Field(
        default="cpu",
        description="Kokoro TTS 推理设备 (cpu, cuda, mps, 或 auto=自动选择)",
    )

    # 通用音频配置
    audio_sample_rate: int = Field(
        default=16000,
        description="音频采样率 (Hz)",
    )
    audio_chunk_size: int = Field(
        default=512,
        description="流式音频块大小",
    )
    temp_dir: Path | None = Field(
        default=None,
        description="临时音频文件目录",
    )


class Settings(BaseSettings):
    """应用统一配置类.

    整合了所有子系统的配置,使用环境变量支持动态配置.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_nested_delimiter="__",
    )

    # ========== 应用基础配置 ==========
    app_name: str = Field(default="Jarvis", description="应用名称")
    app_version: str = Field(default="0.1.0", description="应用版本")
    debug: bool = Field(default=False, description="调试模式")
    environment: Literal["development", "staging", "production"] = Field(
        default="development", description="运行环境"
    )

    # ========== 服务器配置 ==========
    host: str = Field(default="0.0.0.0", description="服务器地址")
    port: int = Field(default=8000, ge=1, le=65535, description="服务器端口")
    reload: bool = Field(default=False, description="热重载")

    # ========== CORS 配置 ==========
    cors_origins: str | list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="允许的跨域源",
    )
    cors_credentials: bool = Field(default=True, description="允许携带凭证")
    cors_methods: str | list[str] = Field(default=["*"], description="允许的 HTTP 方法")
    cors_headers: str | list[str] = Field(default=["*"], description="允许的 HTTP 头")

    # ========== LiteLLM 配置 ==========
    deepseek_api_key: str = Field(default="", description="DeepSeek API Key")
    deepseek_base_url: str = Field(
        default="https://api.deepseek.com/v1", description="DeepSeek API 基础 URL"
    )
    default_model: str = Field(default="deepseek/deepseek-chat", description="默认使用的模型")

    # 可选的其他模型配置
    openai_api_key: str = Field(default="", description="OpenAI API Key")
    openai_base_url: str = Field(
        default="https://api.openai.com/v1", description="OpenAI API 基础 URL"
    )
    anthropic_api_key: str = Field(default="", description="Anthropic API Key")

    # Exa 搜索配置
    exa_api_key: str = Field(default="", description="Exa API Key (用于 Web 搜索)")

    # 阿里云百炼配置
    dashscope_api_key: str = Field(default="", description="阿里云百炼 API Key")
    dashscope_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="百炼 API 基础 URL (北京地域)",
    )
    dashscope_embedding_model: str = Field(
        default="text-embedding-v4", description="百炼 Embedding 模型"
    )

    # LiteLLM 设置
    litellm_log: str = Field(default="INFO", description="LiteLLM 日志级别")
    litellm_drop_params: bool = Field(default=True, description="丢弃不支持的参数")
    litellm_max_retries: int = Field(default=3, ge=0, description="最大重试次数")
    litellm_timeout: int = Field(default=300, ge=1, description="请求超时时间 (秒)")

    # ========== 模型配置 ==========
    max_tokens: int = Field(default=4096, ge=1, description="最大 token 数")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="温度参数")
    stream_enabled: bool = Field(default=True, description="是否启用流式响应")
    fallback_models: str | list[str] = Field(default=[], description="备用模型列表 (按优先级排序)")

    # ========== Agent 配置 ==========
    agent_max_iterations: int = Field(default=5, ge=1, description="Agent 最大迭代次数")
    agent_timeout: int = Field(default=180, ge=1, description="Agent 超时时间 (秒)")

    # ========== 记忆管理配置 ==========
    memory_config: MemoryConfig = Field(
        default_factory=MemoryConfig,
        description="简单记忆管理配置 (对话历史)",
    )

    memory_v2_config: MemoryV2Config = Field(
        default_factory=MemoryV2Config,
        description="Memory V2 配置 (智能记忆 + LLM 抽取)",
    )

    # ========== 语音模块配置 ==========
    voice_config: VoiceConfig = Field(
        default_factory=VoiceConfig,
        description="语音模块配置 (ASR + VAD + TTS)",
    )

    # ========== 日志配置 ==========
    log_level: str = Field(default="INFO", description="日志级别")
    log_format: Literal["json", "text"] = Field(default="json", description="日志格式")
    log_file: str = Field(default="logs/app.log", description="日志文件路径")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """解析 CORS origins,支持逗号分隔的字符串."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("cors_methods", mode="before")
    @classmethod
    def parse_cors_methods(cls, v: str | list[str]) -> list[str]:
        """解析 CORS methods,支持逗号分隔的字符串或 * 通配符."""
        if isinstance(v, str):
            # 如果是单个 *,返回通配符列表
            if v.strip() == "*":
                return ["*"]
            return [method.strip() for method in v.split(",") if method.strip()]
        return v

    @field_validator("cors_headers", mode="before")
    @classmethod
    def parse_cors_headers(cls, v: str | list[str]) -> list[str]:
        """解析 CORS headers,支持逗号分隔的字符串或 * 通配符."""
        if isinstance(v, str):
            # 如果是单个 *,返回通配符列表
            if v.strip() == "*":
                return ["*"]
            return [header.strip() for header in v.split(",") if header.strip()]
        return v

    @field_validator("fallback_models", mode="before")
    @classmethod
    def parse_fallback_models(cls, v: str | list[str]) -> list[str]:
        """解析备用模型列表,支持逗号分隔的字符串."""
        if isinstance(v, str):
            return [model.strip() for model in v.split(",") if model.strip()]
        return v

    @property
    def is_production(self) -> bool:
        """判断是否为生产环境."""
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        """判断是否为开发环境."""
        return self.environment == "development"


@lru_cache
def get_settings() -> Settings:
    """获取应用配置 (单例模式)."""
    return Settings()
