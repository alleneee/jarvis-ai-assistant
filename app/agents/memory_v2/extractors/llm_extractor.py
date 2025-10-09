"""使用 LLM 进行事实抽取和记忆决策."""

import json
import logging
from typing import Any

from app.agents.memory_v2.models import ExtractedFact, MemoryAction

logger = logging.getLogger(__name__)


class LLMFactExtractor:
    """
    LLM 事实抽取器（借鉴 mem0 的设计）.

    功能：
    1. 从对话中提取关键事实
    2. 判断事实是否需要存入长期记忆
    3. 决定对现有记忆的操作（ADD/UPDATE/DELETE）
    """

    FACT_EXTRACTION_PROMPT = """你是一个专业的记忆管理助手。请从以下对话中提取关键事实和信息。

对话内容：
{messages}

提取规则：
1. 提取用户的个人信息、偏好、兴趣爱好
2. 提取重要的需求、目标、意图
3. 提取有价值的知识点和见解
4. 忽略闲聊、问候等无实质内容
5. 每个事实应简洁明确，易于理解

返回 JSON 格式（确保是有效的 JSON）：
{{
    "facts": [
        {{
            "text": "事实描述",
            "confidence": 0.9,
            "category": "preference|goal|knowledge|personal"
        }}
    ]
}}"""

    ACTION_DECISION_PROMPT = """你是一个记忆管理专家。请判断如何处理新的事实信息。

现有相关记忆：
{existing_memories}

新事实：
{new_fact}

决策规则：
1. **ADD**: 如果是全新的、与现有记忆无关的信息
2. **UPDATE**: 如果新事实更新或补充了现有记忆（需指定要更新的记忆 ID 和新内容）
3. **DELETE**: 如果新事实表明某条旧记忆已经过时或错误
4. **NONE**: 如果新事实与现有记忆重复，无需任何操作

返回 JSON 格式：
{{
    "type": "ADD|UPDATE|DELETE|NONE",
    "memory_id": "要操作的记忆ID（UPDATE/DELETE时必填）",
    "text": "新的记忆文本（ADD/UPDATE时必填）",
    "reason": "操作原因说明"
}}"""

    def __init__(self, llm_client: Any):
        """
        初始化事实抽取器.

        Args:
            llm_client: LLM 客户端（litellm 或类似接口）
        """
        self.llm = llm_client

    async def extract_facts(
        self,
        messages: list[dict[str, str]],
        max_facts: int = 10,
    ) -> list[ExtractedFact]:
        """
        从对话中提取事实.

        Args:
            messages: 对话消息列表 [{"role": "user", "content": "..."}]
            max_facts: 最多提取的事实数量

        Returns:
            提取的事实列表
        """
        try:
            # 格式化消息
            formatted_messages = self._format_messages(messages)

            # 调用 LLM
            response = await self.llm.generate_response(
                messages=[
                    {
                        "role": "system",
                        "content": self.FACT_EXTRACTION_PROMPT.format(
                            messages=formatted_messages
                        ),
                    }
                ],
                response_format={"type": "json_object"},
            )

            # 解析响应
            response = self._remove_code_blocks(response)
            data = json.loads(response)
            facts_data = data.get("facts", [])

            # 转换为模型
            facts = []
            for fact_dict in facts_data[:max_facts]:
                if isinstance(fact_dict, str):
                    # 兼容简单字符串格式
                    facts.append(
                        ExtractedFact(
                            text=fact_dict,
                            confidence=1.0,
                        )
                    )
                else:
                    facts.append(ExtractedFact(**fact_dict))

            logger.info(f"Extracted {len(facts)} facts from conversation")
            return facts

        except Exception as e:
            logger.error(f"Failed to extract facts: {e}")
            return []

    async def decide_action(
        self,
        new_fact: str,
        existing_memories: list[dict[str, Any]],
    ) -> MemoryAction:
        """
        决定对新事实应采取的操作.

        Args:
            new_fact: 新提取的事实
            existing_memories: 相似的现有记忆列表

        Returns:
            记忆操作决策
        """
        try:
            # 如果没有相似记忆，直接添加
            if not existing_memories:
                return MemoryAction(
                    type="ADD",
                    text=new_fact,
                    reason="No similar existing memories",
                )

            # 格式化现有记忆
            formatted_memories = json.dumps(
                [
                    {
                        "id": str(mem.get("id")),
                        "text": mem.get("memory_text", mem.get("text", "")),
                        "score": mem.get("score", 0),
                    }
                    for mem in existing_memories
                ],
                ensure_ascii=False,
                indent=2,
            )

            # 调用 LLM 决策
            response = await self.llm.generate_response(
                messages=[
                    {
                        "role": "user",
                        "content": self.ACTION_DECISION_PROMPT.format(
                            existing_memories=formatted_memories,
                            new_fact=new_fact,
                        ),
                    }
                ],
                response_format={"type": "json_object"},
            )

            # 解析响应
            response = self._remove_code_blocks(response)
            data = json.loads(response)

            action = MemoryAction(**data)
            logger.info(
                f"Decided action: {action.type} for fact: {new_fact[:50]}..."
            )
            return action

        except Exception as e:
            logger.error(f"Failed to decide action: {e}")
            # 默认添加
            return MemoryAction(
                type="ADD",
                text=new_fact,
                reason="Error in decision making, defaulting to ADD",
            )

    def _format_messages(self, messages: list[dict[str, str]]) -> str:
        """格式化消息列表为文本."""
        formatted = []
        for msg in messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            formatted.append(f"{role}: {content}")
        return "\n".join(formatted)

    @staticmethod
    def _remove_code_blocks(text: str) -> str:
        """移除 markdown 代码块标记."""
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()
