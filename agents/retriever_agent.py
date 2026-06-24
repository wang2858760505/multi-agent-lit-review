"""
RetrieverAgent — 文献检索专家。
负责：将研究方向转为英文关键词 + 调用 Arxiv 搜索。
"""
import logging
from typing import Dict, List

from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import PromptTemplate

from agents.base import BaseAgent
from tools.arxiv_tool import ArxivSearchTool
from tools.citation_tracker import CitationTracker


class RetrieverAgent(BaseAgent):
    """文献检索智能体 — 负责关键词生成和文献搜索。"""

    role_name = "RetrieverAgent"
    system_prompt = (
        "你是一个专业的学术文献检索专家。你的任务是：\n"
        "1. 将用户的中文研究方向提炼为精准的英文搜索关键词表达式\n"
        "2. 使用布尔运算符（AND, OR）和字段限定来提高检索精度\n"
        "3. 当之前的搜索结果不足时，自动扩大搜索范围或使用同义词\n"
        "输出要求：只返回关键词表达式，不要解释。"
    )

    def __init__(
        self,
        llm: BaseChatModel,
        logger: logging.Logger,
        arxiv_tool: ArxivSearchTool,
        citation_tracker: CitationTracker,
    ) -> None:
        super().__init__(llm, logger)
        self.arxiv_tool = arxiv_tool
        self.citation_tracker = citation_tracker

    def generate_keywords(self, direction: str, previous_attempts: int = 0) -> str:
        """生成 Arxiv 搜索关键词。"""
        self.log_action(f"根据研究方向生成关键词: {direction}")

        tip = ""
        if previous_attempts > 0:
            tip = (
                f"（提示：这是第 {previous_attempts + 1} 次尝试，"
                "之前的结果太少，请扩大搜索范围或使用更通用的同义词）"
            )

        prompt = PromptTemplate.from_template(
            self.system_prompt + "\n\n"
            "研究方向：{direction}\n{tip}\n"
            "请生成用于在 Arxiv 上搜索的纯英文关键词表达式："
        )
        chain = prompt | self.llm
        keywords = chain.invoke({"direction": direction, "tip": tip}).content.strip()
        self.log_action(f"生成的关键词: {keywords}")
        return keywords

    def search(self, keywords: str) -> List[Dict]:
        """执行 Arxiv 搜索并注册引用。"""
        papers = self.arxiv_tool.search(keywords)
        for paper in papers:
            self.citation_tracker.add_from_arxiv(paper)
        return papers

    def act(self, state: dict) -> dict:
        """RetrieverAgent 统一入口 — 生成关键词并搜索。"""
        direction = state.get("initial_direction", "")
        attempts = state.get("search_attempts", 0)

        keywords = self.generate_keywords(direction, attempts)
        papers = self.search(keywords)

        return {
            "search_keywords": keywords,
            "arxiv_results": papers,
            "search_attempts": attempts + 1,
            "agent_actions": self.collect_actions(),
        }
