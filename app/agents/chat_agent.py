"""聊天 Agent 实现，基于 Agno 2.0+ API（集成 mem0 风格的记忆管理）."""

import logging
import uuid
from collections.abc import AsyncIterator, Sequence
from typing import Any

from agno.agent import Agent, RunOutput
from agno.models.litellm import LiteLLM
from agno.tools.exa import ExaTools

from app.agents.base import BaseAgent
from app.agents.memory import MemoryStoreBase, create_memory_store
from app.agents.memory_v2 import MemoryManager
from app.config import Settings
from app.core.embeddings import get_embedding_model
from app.core.exceptions import AgentExecutionError, AgentValidationError
from app.core.llm_wrapper import AgnoLLMWrapper
from app.schemas.chat import Message, StreamChunk, UsageInfo
from app.voice.manager import VoiceManager

logger = logging.getLogger(__name__)


class ChatAgent(BaseAgent):
    """聊天 Agent，使用 Agno 2.0+ 和 LiteLLM."""

    def __init__(self, settings: Settings) -> None:
        """
        初始化聊天 Agent（借鉴 mem0 的记忆管理设计）.

        Args:
            settings: 应用配置
        """
        super().__init__(settings)
        self._agent: Agent | None = None
        self._model: LiteLLM | None = None

        # 简单记忆管理：用于对话历史
        self.memory_store: MemoryStoreBase = create_memory_store(settings.memory_config)

        # 会话 ID：初始化为配置指定或随机 UUID，可在执行时覆盖
        self.session_id = settings.memory_config.session_id or str(uuid.uuid4())

        # Memory V2：多维度记忆管理（长期知识）
        self.memory_v2: MemoryManager | None = None
        # 默认使用会话 ID 作为用户 ID
        self.user_id = self.session_id

        # 语音功能（可选）
        self.voice_manager: VoiceManager | None = None
        self.voice_enabled = False
        # 本地会话缓存，用于快速访问当前会话历史（避免在测试或失败情况下丢失）
        self._conversation_cache: list[Message] = []

    async def initialize(self) -> None:
        """初始化 Agno Agent and Memory V2."""
        logger.info("Initializing ChatAgent with Agno 2.0, ExaTools, and Memory V2")

        # 使用 LiteLLM 作为模型提供者
        self._model = LiteLLM(
            id=self.settings.default_model,
            api_key=self.settings.deepseek_api_key,
        )

        # 初始化工具列表
        tools = []

        # 如果配置了 Exa API Key，添加 ExaTools
        if hasattr(self.settings, "exa_api_key") and self.settings.exa_api_key:
            logger.info("Adding ExaTools for web search")
            exa_tools = ExaTools(
                api_key=self.settings.exa_api_key,
                # 启用搜索功能
                enable_search=True,
                enable_get_contents=True,
                # 可以根据需要启用其他功能
                # enable_find_similar=True,
                # enable_answer=True,
            )
            tools.append(exa_tools)
        else:
            logger.warning("Exa API Key not configured, web search disabled")

        # 创建 Agno Agent
        self._agent = Agent(
            model=self._model,
            tools=tools if tools else None,
            markdown=True,
            telemetry=False,
            description="智能助手，可以回答问题、进行对话，并通过网络搜索获取最新信息",
        )

        # 初始化 Memory V2（多维度记忆管理）
        try:
            # 创建 LLM 封装（用于事实抽取）
            llm_wrapper = AgnoLLMWrapper(self._model)

            # 创建 Embedding 模型（根据配置选择 API 或本地实现）
            embedding_model = get_embedding_model()

            # 创建 MemoryManager
            self.memory_v2 = MemoryManager(
                config=self.settings.memory_v2_config,
                llm_client=llm_wrapper,
                embedding_model=embedding_model,
            )

            # 初始化 Memory V2（创建数据库表等）
            # 注意：这需要 PostgreSQL + pgvector
            await self.memory_v2.initialize()
            logger.info("Memory V2 initialized successfully")

        except Exception as e:
            logger.warning(f"Failed to initialize Memory V2: {e}")
            logger.warning("Continuing without Memory V2 (long-term knowledge disabled)")
            self.memory_v2 = None

        # 初始化语音功能（如果配置启用）
        try:
            from app.voice.deps import get_voice_manager

            self.voice_manager = get_voice_manager()
            await self.voice_manager.initialize()
            self.voice_enabled = True
            logger.info("Voice functionality initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize voice functionality: {e}")
            logger.warning("Continuing without voice support")
            self.voice_manager = None
            self.voice_enabled = False

        self._initialized = True
        logger.info(f"ChatAgent initialized successfully with {len(tools)} tool(s)")

    async def execute(
        self,
        user_message: str,
        model: str | None = None,
        stream: bool = False,
        temperature: float | None = None,
        max_tokens: int | None = None,
        session_id: str | None = None,
        conversation_history: Sequence[Message] | None = None,
    ) -> tuple[str, str, UsageInfo | None] | AsyncIterator[StreamChunk]:
        """
        执行聊天任务.

        Args:
            user_message: 用户消息
            model: 指定的模型
            stream: 是否流式响应
            temperature: 温度参数
            max_tokens: 最大 token 数
            session_id: 会话 ID（用于跨请求共享上下文）
            conversation_history: 外部传入的对话历史

        Returns:
            非流式: (回复, 模型, 使用信息)
            流式: StreamChunk 迭代器
        """
        if not self._initialized or not self._agent:
            raise AgentExecutionError("Agent 未初始化")

        if not user_message or not user_message.strip():
            raise AgentValidationError("用户消息不能为空")

        logger.info(
            "Executing chat",
            extra={
                "preview": user_message[:50],
                "model": model or self.settings.default_model,
                "stream": stream,
                "session_id": session_id,
            },
        )

        self._prepare_session(session_id)
        await self._sync_external_history(conversation_history)
        self._configure_model(model, temperature, max_tokens)

        try:
            if stream:
                return self._execute_stream(user_message, temperature, max_tokens)
            return await self._execute_sync(user_message, temperature, max_tokens)
        except Exception as e:
            logger.error(f"Chat execution failed: {e}")
            raise AgentExecutionError(f"执行失败: {e}")

    async def _execute_sync(
        self,
        user_message: str,
        temperature: float | None,
        max_tokens: int | None,
    ) -> tuple[str, str, UsageInfo | None]:
        """执行非流式聊天."""
        if not self._agent:
            raise AgentExecutionError("Agent 未初始化")

        messages_payload = await self._build_messages(user_message)
        run_kwargs = self._build_run_kwargs(temperature, max_tokens)

        # 使用 Agno 的 run 方法
        response: RunOutput = await self._agent.arun(messages_payload, **run_kwargs)

        # 提取响应内容
        content = response.content or ""
        model_used = self._model.id if self._model else self.settings.default_model

        # 提取使用信息
        usage = None
        if hasattr(response, "metrics") and response.metrics:
            usage = UsageInfo(
                prompt_tokens=response.metrics.input_tokens or 0,
                completion_tokens=response.metrics.output_tokens or 0,
                total_tokens=response.metrics.total_tokens or 0,
            )

        # 更新对话历史
        await self._update_history(user_message, content)

        return content, model_used, usage

    async def _execute_stream(
        self,
        user_message: str,
        temperature: float | None,
        max_tokens: int | None,
    ) -> AsyncIterator[StreamChunk]:
        """执行流式聊天."""
        if not self._agent:
            raise AgentExecutionError("Agent 未初始化")

        full_response = []
        messages_payload = await self._build_messages(user_message)
        run_kwargs = self._build_run_kwargs(temperature, max_tokens)

        # 使用 Agno 的流式 API
        async for chunk in self._agent.arun(messages_payload, stream=True, **run_kwargs):
            content = chunk.content or ""
            full_response.append(content)

            yield StreamChunk(
                content=content,
                finish_reason=chunk.event if hasattr(chunk, "event") else None,
                model_used=self._model.id if self._model else self.settings.default_model,
            )

        # 更新对话历史
        complete_response = "".join(full_response)
        await self._update_history(user_message, complete_response)

    def _prepare_session(self, session_id: str | None) -> None:
        """确保当前会话 ID 和用户 ID 有效."""
        if session_id:
            if session_id != self.session_id:
                self.session_id = session_id
                self.user_id = session_id
                # 切换会话时刷新本地缓存
                self._conversation_cache = []
        elif not self.session_id:
            self.session_id = str(uuid.uuid4())
            self.user_id = self.session_id

    async def _sync_external_history(self, conversation_history: Sequence[Message] | None) -> None:
        """根据外部提供的历史同步内存存储."""
        if not conversation_history:
            return

        await self.memory_store.clear_session(self.session_id)
        self._conversation_cache = []
        for msg in conversation_history:
            await self.memory_store.add_message(
                session_id=self.session_id,
                role=msg.role,
                content=msg.content,
            )
            self._append_to_cache(msg.role, msg.content)

    def _configure_model(
        self,
        model: str | None,
        temperature: float | None,
        max_tokens: int | None,
    ) -> None:
        """根据请求配置模型参数."""
        target_model = model or self.settings.default_model

        if not self._model or self._model.id != target_model:
            api_key = self._resolve_model_api_key(target_model)
            self._model = LiteLLM(
                id=target_model,
                api_key=api_key,
            )
            if self._agent:
                self._agent.model = self._model

        # 同步温度和最大 token
        self._model.temperature = temperature if temperature is not None else self.settings.temperature
        self._model.max_tokens = max_tokens or self.settings.max_tokens

    async def _build_messages(self, user_message: str) -> list[dict[str, str]]:
        """构造发送给 LLM 的消息序列."""
        history_messages = await self.memory_store.get_messages(self.session_id)
        if not history_messages and self._conversation_cache:
            history_messages = list(self._conversation_cache)

        formatted = [
            {"role": msg.role, "content": msg.content}
            for msg in history_messages
        ]
        formatted.append({"role": "user", "content": user_message})
        return formatted

    def _build_run_kwargs(
        self,
        temperature: float | None,
        max_tokens: int | None,
    ) -> dict[str, Any]:
        """构造传递给 Agent.run 的参数."""
        kwargs: dict[str, Any] = {
            "user_id": self.user_id,
            "session_id": self.session_id,
        }

        if temperature is not None:
            kwargs["temperature"] = temperature
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        return kwargs

    def _append_to_cache(self, role: str, content: str) -> None:
        """在本地缓存中追加一条消息并截断到配置的长度."""
        self._conversation_cache.append(
            Message(
                role=role,
                content=content,
            )
        )
        max_items = self.settings.memory_config.max_history_length * 2
        if len(self._conversation_cache) > max_items:
            self._conversation_cache = self._conversation_cache[-max_items:]

    def _resolve_model_api_key(self, model_id: str) -> str | None:
        """根据模型名称解析需要的 API Key."""
        if model_id.startswith("deepseek"):
            return self.settings.deepseek_api_key or None
        if "gpt" in model_id or model_id.startswith("o"):
            return self.settings.openai_api_key or None
        if "claude" in model_id or "anthropic" in model_id:
            return self.settings.anthropic_api_key or None
        return None

    def _resolve_embedding_api_key(self) -> str | None:
        """为 embedding 模型选择可用的 API Key."""
        if self.settings.openai_api_key:
            return self.settings.openai_api_key
        if self.settings.deepseek_api_key:
            return self.settings.deepseek_api_key
        return None

    async def _update_history(self, user_message: str, assistant_response: str) -> None:
        """更新对话历史（使用记忆存储 + Memory V2）."""
        if not self.session_id:
            # 当 session 未初始化时，跳过记忆存储
            return

        # 添加到简单记忆存储（对话历史）
        await self.memory_store.add_message(
            session_id=self.session_id,
            role="user",
            content=user_message,
        )
        self._append_to_cache("user", user_message)

        await self.memory_store.add_message(
            session_id=self.session_id,
            role="assistant",
            content=assistant_response,
        )
        self._append_to_cache("assistant", assistant_response)

        # 添加到 Memory V2（自动提取事实到长期记忆）
        if self.memory_v2:
            try:
                result = await self.memory_v2.add(
                    messages=[
                        {"role": "user", "content": user_message},
                        {"role": "assistant", "content": assistant_response},
                    ],
                    user_id=self.user_id,
                    extract_facts=True,  # 启用事实抽取
                )

                if result.facts_extracted:
                    logger.info(
                        f"Extracted {len(result.facts_extracted)} facts: {result.facts_extracted}"
                    )
                    logger.info(f"Long-term memory operations: {len(result.long_term_results)}")

            except Exception as e:
                logger.warning(f"Failed to update Memory V2: {e}")

    async def cleanup(self) -> None:
        """清理 Agent 资源（包括记忆存储 + Memory V2）."""
        logger.info("Cleaning up ChatAgent")

        if self.session_id:
            await self.memory_store.clear_session(self.session_id)
        self._conversation_cache = []

        # 清理 Memory V2
        if self.memory_v2:
            try:
                await self.memory_v2.cleanup()
                logger.info("Memory V2 cleaned up")
            except Exception as e:
                logger.warning(f"Failed to cleanup Memory V2: {e}")

        self._agent = None
        self._model = None
        self.memory_v2 = None
        self._initialized = False
        logger.info("ChatAgent cleaned up")
        # 重置会话信息，等待下次 execute 设置
        base_session = self.settings.memory_config.session_id or str(uuid.uuid4())
        self.session_id = base_session
        self.user_id = base_session
        self._conversation_cache = []

    async def clear_history(self) -> None:
        """清空对话历史."""
        await self.memory_store.clear_session(self.session_id)
        self._conversation_cache = []
        logger.info("Conversation history cleared")

    async def get_history(self, limit: int | None = None) -> list[Message]:
        """
        获取对话历史.

        Args:
            limit: 返回消息数量限制（可选）

        Returns:
            消息列表
        """
        messages = await self.memory_store.get_messages(self.session_id, limit=limit)
        if messages:
            return messages

        if limit is not None:
            return self._conversation_cache[-limit:]
        return list(self._conversation_cache)

    # ==================== 语音功能扩展 ====================

    async def process_voice_input(
        self,
        audio_data: bytes,
        language: str | None = None,
        use_vad: bool = True,
    ) -> str | None:
        """
        处理语音输入（ASR）.

        Args:
            audio_data: 音频数据（字节）
            language: 语言代码（如 'zh', 'en'）
            use_vad: 是否使用 VAD 过滤

        Returns:
            识别的文本，如果没有语音返回 None

        Raises:
            AgentExecutionError: 语音功能未启用或处理失败
        """
        if not self.voice_enabled or not self.voice_manager:
            raise AgentExecutionError("Voice functionality not enabled")

        try:
            return await self.voice_manager.process_voice_input(
                audio_data=audio_data,
                language=language,
                use_vad=use_vad,
            )
        except Exception as e:
            logger.error(f"Voice input processing failed: {e}")
            raise AgentExecutionError(f"Voice input failed: {e}")

    async def synthesize_speech(
        self,
        text: str,
        voice: str | None = None,
        **kwargs,
    ) -> bytes:
        """
        合成语音（TTS）.

        Args:
            text: 要合成的文本
            voice: 语音标识符（如 'zh-CN-XiaoxiaoNeural'）
            **kwargs: 其他 TTS 参数（rate, volume, pitch）

        Returns:
            音频数据（字节）

        Raises:
            AgentExecutionError: 语音功能未启用或合成失败
        """
        if not self.voice_enabled or not self.voice_manager:
            raise AgentExecutionError("Voice functionality not enabled")

        try:
            return await self.voice_manager.synthesize_speech(
                text=text,
                voice=voice,
                **kwargs,
            )
        except Exception as e:
            logger.error(f"Speech synthesis failed: {e}")
            raise AgentExecutionError(f"Speech synthesis failed: {e}")

    async def voice_chat(
        self,
        message: str | bytes,
        language: str | None = None,
        use_vad: bool = True,
        synthesize_response: bool = False,
        voice: str | None = None,
    ) -> dict[str, str | bytes]:
        """
        灵活的对话流程，支持多种输入输出组合.

        支持的模式:
        - 文本输入 → 文本输出 (纯文本对话)
        - 文本输入 → 语音输出 (TTS only)
        - 语音输入 → 文本输出 (ASR only)
        - 语音输入 → 语音输出 (完整语音对话)

        Args:
            message: 输入消息（文本字符串或音频字节）
            language: 识别语言（仅语音输入时使用）
            use_vad: 是否使用 VAD（仅语音输入时使用）
            synthesize_response: 是否合成语音响应
            voice: TTS 语音（仅合成时使用）

        Returns:
            包含 'user_text', 'assistant_text', 'assistant_audio'（可选）的字典

        Raises:
            AgentExecutionError: 处理失败
        """
        # Step 1: 处理输入（ASR 或直接使用文本）
        if isinstance(message, bytes):
            # 语音输入 - 需要 ASR 功能
            if not self.voice_enabled or not self.voice_manager:
                raise AgentExecutionError("Voice functionality not enabled for audio input")

            user_text = await self.process_voice_input(
                audio_data=message,
                language=language,
                use_vad=use_vad,
            )

            if not user_text:
                return {
                    "user_text": "",
                    "assistant_text": "未检测到语音",
                }

            logger.info(f"Recognized: {user_text[:100]}...")
        else:
            # 文本输入 - 直接使用
            user_text = message
            logger.info(f"Processing text: {user_text[:100]}...")

        # Step 2: LLM 处理（统一的对话逻辑，无论输入类型）
        assistant_text, _, _ = await self._execute_sync(
            user_message=user_text,
            temperature=None,
            max_tokens=None,
        )

        # Step 3: 准备响应
        result = {
            "user_text": user_text,
            "assistant_text": assistant_text,
        }

        # Step 4: TTS（可选，根据参数决定）
        if synthesize_response:
            if not self.voice_enabled or not self.voice_manager:
                logger.warning("TTS requested but voice functionality not available")
            else:
                try:
                    audio = await self.synthesize_speech(text=assistant_text, voice=voice)
                    result["assistant_audio"] = audio
                    logger.info("Response synthesized successfully")
                except Exception as e:
                    logger.warning(f"Failed to synthesize response: {e}")

        return result
