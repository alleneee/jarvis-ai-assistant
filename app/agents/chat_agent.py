"""聊天 Agent 实现，基于 Agno 2.0+ API（集成 mem0 风格的记忆管理）."""

import logging
import uuid
from collections.abc import AsyncIterator

from agno.agent import Agent, RunOutput
from agno.models.litellm import LiteLLM
from agno.tools.exa import ExaTools

from app.agents.base import BaseAgent
from app.agents.memory import MemoryStoreBase, create_memory_store
from app.agents.memory_v2 import MemoryManager
from app.config import Settings
from app.core.embeddings import DashScopeEmbeddings
from app.core.exceptions import AgentExecutionError, AgentValidationError
from app.core.llm_wrapper import AgnoLLMWrapper
from app.schemas.chat import Message, StreamChunk, UsageInfo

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

        # 会话 ID：每个 ChatAgent 实例对应一个会话
        self.session_id = settings.memory_config.session_id or str(uuid.uuid4())

        # Memory V2：多维度记忆管理（长期知识）
        self.memory_v2: MemoryManager | None = None
        # 使用会话 ID 作为用户 ID（或者可以从其他地方获取）
        self.user_id = self.session_id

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

            # 创建 Embedding 模型（使用阿里云百炼）
            embedding_model = DashScopeEmbeddings(
                model=self.settings.dashscope_embedding_model,
                api_key=self.settings.dashscope_api_key,
                base_url=self.settings.dashscope_base_url,
            )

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

        self._initialized = True
        logger.info(f"ChatAgent initialized successfully with {len(tools)} tool(s)")

    async def execute(
        self,
        user_message: str,
        model: str | None = None,
        stream: bool = False,
        temperature: float | None = None,
        max_tokens: int | None = None,
        include_history: bool = True,
    ) -> tuple[str, str, UsageInfo | None] | AsyncIterator[StreamChunk]:
        """
        执行聊天任务.

        Args:
            user_message: 用户消息
            model: 指定的模型（可选）
            stream: 是否流式响应
            temperature: 温度参数
            max_tokens: 最大 token 数
            include_history: 是否包含对话历史

        Returns:
            非流式: (回复, 模型, 使用信息)
            流式: StreamChunk 迭代器
        """
        if not self._initialized or not self._agent:
            raise AgentExecutionError("Agent 未初始化")

        if not user_message or not user_message.strip():
            raise AgentValidationError("用户消息不能为空")

        logger.info(f"Executing chat with message: {user_message[:50]}...")

        try:
            if stream:
                return self._execute_stream(user_message)
            return await self._execute_sync(user_message)
        except Exception as e:
            logger.error(f"Chat execution failed: {e}")
            raise AgentExecutionError(f"执行失败: {e}")

    async def _execute_sync(
        self,
        user_message: str,
    ) -> tuple[str, str, UsageInfo | None]:
        """执行非流式聊天."""
        if not self._agent:
            raise AgentExecutionError("Agent 未初始化")

        # 使用 Agno 的 run 方法
        response: RunOutput = await self._agent.arun(user_message)

        # 提取响应内容
        content = response.content or ""
        model_used = self.settings.default_model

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
    ) -> AsyncIterator[StreamChunk]:
        """执行流式聊天."""
        if not self._agent:
            raise AgentExecutionError("Agent 未初始化")

        full_response = []

        # 使用 Agno 的流式 API
        async for chunk in self._agent.arun(user_message, stream=True):
            content = chunk.content or ""
            full_response.append(content)

            yield StreamChunk(
                content=content,
                finish_reason=chunk.event if hasattr(chunk, "event") else None,
                model_used=self.settings.default_model,
            )

        # 更新对话历史
        complete_response = "".join(full_response)
        await self._update_history(user_message, complete_response)

    async def _update_history(
        self, user_message: str, assistant_response: str
    ) -> None:
        """更新对话历史（使用记忆存储 + Memory V2）."""
        # 添加到简单记忆存储（对话历史）
        await self.memory_store.add_message(
            session_id=self.session_id,
            role="user",
            content=user_message,
        )

        await self.memory_store.add_message(
            session_id=self.session_id,
            role="assistant",
            content=assistant_response,
        )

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
                        f"Extracted {len(result.facts_extracted)} facts: "
                        f"{result.facts_extracted}"
                    )
                    logger.info(
                        f"Long-term memory operations: {len(result.long_term_results)}"
                    )

            except Exception as e:
                logger.warning(f"Failed to update Memory V2: {e}")

    async def cleanup(self) -> None:
        """清理 Agent 资源（包括记忆存储 + Memory V2）."""
        logger.info("Cleaning up ChatAgent")

        # 清理简单记忆存储
        await self.memory_store.cleanup()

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

    async def clear_history(self) -> None:
        """清空对话历史."""
        await self.memory_store.clear_session(self.session_id)
        logger.info("Conversation history cleared")

    async def get_history(self, limit: int | None = None) -> list[Message]:
        """
        获取对话历史.

        Args:
            limit: 返回消息数量限制（可选）

        Returns:
            消息列表
        """
        return await self.memory_store.get_messages(self.session_id, limit=limit)
