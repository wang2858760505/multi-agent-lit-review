"""
ReviewerAgent — 学术审稿人。
负责：论文相关性筛选 + PDF 精读提取关键信息。
"""
import json
import logging
from typing import Dict, List

from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import PromptTemplate

from agents.base import BaseAgent
from tools.pdf_parser import PDFParserTool
from tools.citation_tracker import CitationTracker


class ReviewerAgent(BaseAgent):
    """审稿智能体 — 筛选论文并精读提取关键信息。"""

    role_name = "ReviewerAgent"
    system_prompt = (
        "你是一个严谨的学术审稿人。你的任务是：\n"
        "1. 判断论文是否与研究方向和核心问题直接相关\n"
        "2. 只回答结构化的 JSON，不要附加解释文字\n"
        "判断标准：论文核心研究对象、方法或问题直接匹配方向 → 高度相关；\n"
        "仅术语重合但研究问题不同 → 不相关。"
    )

    def __init__(
        self,
        llm: BaseChatModel,
        logger: logging.Logger,
        pdf_parser: PDFParserTool,
        citation_tracker: CitationTracker,
    ) -> None:
        super().__init__(llm, logger)
        self.pdf_parser = pdf_parser
        self.citation_tracker = citation_tracker

    def is_relevant(self, direction: str, title: str, summary: str) -> bool:
        """判断单篇论文是否与研究方向和核心问题相关（结构化 JSON 输出）。"""
        prompt = PromptTemplate.from_template(
            self.system_prompt + "\n\n"
            "研究方向：{direction}\n"
            "论文标题：{title}\n"
            "论文摘要：{summary}\n\n"
            '请用 JSON 格式回复，仅包含：{{"relevant": true/false, "reason": "一句话理由"}}'
        )
        chain = prompt | self.llm
        raw = chain.invoke({
            "direction": direction,
            "title": title,
            "summary": summary,
        }).content.strip()

        # 尝试 JSON 解析，失败时降级为字符串匹配
        try:
            result = json.loads(raw)
            return bool(result.get("relevant", False))
        except json.JSONDecodeError:
            self.logger.debug("JSON 解析失败，降级为字符串匹配: %s", raw)
            return "是" in raw or "true" in raw.lower()

    def filter_papers(self, direction: str, papers: List[Dict]) -> List[Dict]:
        """筛选强相关文献。"""
        self.log_action(f"开始筛选 {len(papers)} 篇论文...")
        filtered = []
        for paper in papers:
            title = paper.get("title", "")
            summary = paper.get("summary", "")
            if self.is_relevant(direction, title, summary):
                filtered.append(paper)
                self.citation_tracker.add_from_filtered(paper)
                self.logger.debug("  保留: %s", title[:50])
            else:
                self.logger.debug("  过滤: %s", title[:50])

        self.log_action(f"筛选完成，保留 {len(filtered)} / {len(papers)} 篇")
        return filtered

    def deep_read(self, papers: List[Dict]) -> str:
        """深度阅读筛选后的论文。"""
        if not papers:
            self.log_action("没有需要精读的论文")
            return ""
        self.log_action(f"开始精读 {len(papers)} 篇论文...")
        extracted = self.pdf_parser.parse_papers(papers, self.llm)
        self.log_action("精读完成")
        return extracted

    def act(self, state: dict) -> dict:
        """ReviewerAgent 统一入口 — 筛选 + 精读。"""
        direction = state.get("initial_direction", "")
        papers = state.get("arxiv_results", [])

        filtered = self.filter_papers(direction, papers)
        extracted_info = self.deep_read(filtered)

        return {
            "filtered_papers": filtered,
            "extracted_info": extracted_info,
            "agent_actions": self.collect_actions(),
        }
