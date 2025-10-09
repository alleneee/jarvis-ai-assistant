"""应用配置管理模块."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.agents.memory.config import MemoryConfig
from app.agents.memory_v2.config import MemoryV2Config


class Settings(BaseSettings):
    """应用配置类."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        env_nested_delimiter="__",
    )

    # 应用设置
    app_name: str = Field(default="Jarvis", description="应用名称")
    app_version: str = Field(default="0.1.0", description="应用版本")
    debug: bool = Field(default=False, description="调试模式")
    environment: Literal["development", "staging", "production"] = Field(
        default="development", description="运行环境"
    )

    # 服务器配置
    host: str = Field(default="0.0.0.0", description="服务器地址")
    port: int = Field(default=8000, ge=1, le=65535, description="服务器端口")
    reload: bool = Field(default=False, description="热重载")

    # CORS 配置
    cors_origins: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"],
        description="允许的跨域源",
    )
    cors_credentials: bool = Field(default=True, description="允许携带凭证")
    cors_methods: list[str] = Field(default=["*"], description="允许的 HTTP 方法")
    cors_headers: list[str] = Field(default=["*"], description="允许的 HTTP 头")

    # LiteLLM 配置
    deepseek_api_key: str = Field(default="", description="DeepSeek API Key")
    deepseek_base_url: str = Field(
        default="https://api.deepseek.com/v1", description="DeepSeek API 基础 URL"
    )
    default_model: str = Field(
        default="deepseek/deepseek-chat", description="默认使用的模型"
    )

    # 可选的其他模型配置
    openai_api_key: str = Field(default="", description="OpenAI API Key")
    openai_base_url: str = Field(
        default="https://api.openai.com/v1", description="OpenAI API 基础 URL"
    )
    anthropic_api_key: str = Field(default="", description="Anthropic API Key")

    # Exa 搜索配置
    exa_api_key: str = Field(default="", description="Exa API Key for web search")

    # 阿里云百炼配置
    dashscope_api_key: str = Field(default="", description="阿里云百炼 API Key")
    dashscope_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        description="百炼 API 基础 URL（北京地域）",
    )
    dashscope_embedding_model: str = Field(
        default="text-embedding-v4", description="百炼 Embedding 模型"
    )

    # LiteLLM 设置
    litellm_log: str = Field(default="INFO", description="LiteLLM 日志级别")
    litellm_drop_params: bool = Field(default=True, description="丢弃不支持的参数")
    litellm_max_retries: int = Field(default=3, ge=0, description="最大重试次数")
    litellm_timeout: int = Field(default=300, ge=1, description="请求超时时间（秒）")

    # 模型配置
    max_tokens: int = Field(default=4096, ge=1, description="最大 token 数")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="温度参数")
    stream_enabled: bool = Field(default=True, description="是否启用流式响应")
    fallback_models: list[str] = Field(
        default=[], description="备用模型列表（按优先级排序）"
    )

    # Agent 配置
    agent_max_iterations: int = Field(default=5, ge=1, description="Agent 最大迭代次数")
    agent_timeout: int = Field(default=180, ge=1, description="Agent 超时时间（秒）")

    # 记忆管理配置（借鉴 mem0 的配置架构）
    memory_config: MemoryConfig = Field(
        default_factory=MemoryConfig,
        description="记忆管理配置（简单版）",
    )

    # Memory V2 配置（多维度记忆管理）
    memory_v2_config: MemoryV2Config = Field(
        default_factory=MemoryV2Config,
        description="Memory V2 配置（多维度记忆 + LLM 抽取）",
    )

    # 日志配置
    log_level: str = Field(default="INFO", description="日志级别")
    log_format: Literal["json", "text"] = Field(default="json", description="日志格式")
    log_file: str = Field(default="logs/app.log", description="日志文件路径")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str | list[str]) -> list[str]:
        """解析 CORS origins，支持逗号分隔的字符串."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("fallback_models", mode="before")
    @classmethod
    def parse_fallback_models(cls, v: str | list[str]) -> list[str]:
        """解析备用模型列表，支持逗号分隔的字符串."""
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
    """获取应用配置（单例模式）."""
    return Settings()
