"""
Agent 基类 — 三个 Agent 的公共抽象。
"""
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import List

from langchain_core.language_models import BaseChatModel
from state import AgentAction


class BaseAgent(ABC):
    """多智能体基类，封装 LLM 调用、日志和活动追踪。"""

    role_name: str = "BaseAgent"
    system_prompt: str = ""

    def __init__(self, llm: BaseChatModel, logger: logging.Logger) -> None:
        self.llm = llm
        self.logger = logger
        self._actions: List[AgentAction] = []

    def log_action(self, message: str) -> None:
        """记录并输出 Agent 动作。"""
        self.logger.info("[%s] %s", self.role_name, message)
        self._actions.append(AgentAction(
            agent=self.role_name,
            action=message,
            timestamp=datetime.now(timezone.utc).isoformat(),
        ))

    def collect_actions(self) -> List[AgentAction]:
        """清空并返回累积的 action 日志。"""
        actions = self._actions.copy()
        self._actions.clear()
        return actions

    @abstractmethod
    def act(self, state: dict) -> dict:
        """执行 Agent 的主要逻辑。子类必须实现。"""
        ...
