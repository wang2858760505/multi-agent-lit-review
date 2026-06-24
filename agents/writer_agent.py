"""
WriterAgent — 学术写作专家。
负责：综合分析文献、优化研究方向、撰写引用完整的综述报告。
"""
import logging
from typing import List

from langchain_core.language_models import BaseChatModel
from langchain_core.prompts import PromptTemplate

from agents.base import BaseAgent
from tools.citation_tracker import CitationTracker


class WriterAgent(BaseAgent):
    """写作智能体 — 综合分析并撰写学术文献综述。"""

    role_name = "WriterAgent"
    system_prompt = (
        "你是一个经验丰富的学术文献综述撰写专家。你的任务是：\n"
        "1. 综合分析多篇文献，识别主流方法、关联关系和未解决的问题\n"
        "2. 基于文献中的研究空白提出创新性研究方向\n"
        "3. 撰写格式规范、引用完整的学术文献综述报告\n\n"
        "报告结构要求：\n"
        "- 摘要（200字以内）\n"
        "- 引言（背景与研究问题）\n"
        "- 主流方法综述（分类讨论，引用文献编号如 [1] [2]）\n"
        "- 研究空白与挑战\n"
        "- 未来方向与建议\n"
        "- 参考文献列表"
    )

    def __init__(
        self,
        llm: BaseChatModel,
        logger: logging.Logger,
        citation_tracker: CitationTracker,
    ) -> None:
        super().__init__(llm, logger)
        self.citation_tracker = citation_tracker

    def comprehensive_analysis(self, extracted_info: str) -> str:
        """综合分析文献，识别主流方法、关联和共性问题。"""
        self.log_action("开始综合分析文献...")

        prompt = PromptTemplate.from_template(
            "基于以下多篇论文的核心信息：\n{info}\n\n"
            "请进行综合分析：\n"
            "1. 识别主流研究方法和技术路线\n"
            "2. 寻找不同论文之间的关联、支持或矛盾关系\n"
            "3. 总结当前领域未解决的共性问题"
        )
        result = (prompt | self.llm).invoke({"info": extracted_info}).content
        self.log_action("综合分析完成")
        return result

    def optimize_direction(self, initial_direction: str, analysis: str) -> str:
        """基于文献分析提出优化后的研究方向。"""
        self.log_action("正在优化研究方向...")

        prompt = PromptTemplate.from_template(
            "用户的初始研究方向是：{initial}\n"
            "结合以下文献综合分析结果：\n{analysis}\n\n"
            "请为用户提供一个更具体、更有前沿创新性的优化后研究方向建议（300字以内）。"
        )
        result = (prompt | self.llm).invoke({
            "initial": initial_direction,
            "analysis": analysis,
        }).content
        self.log_action("方向优化完成")
        return result

    def write_report(
        self,
        optimized_direction: str,
        analysis: str,
        extracted_info: str,
    ) -> str:
        """撰写学术文献综述报告。"""
        self.log_action("正在撰写最终报告...")

        references = self.citation_tracker.format_references()

        prompt = PromptTemplate.from_template(
            self.system_prompt + "\n\n"
            "优化后的研究方向建议：{opt_dir}\n"
            "综合分析结果：{analysis}\n"
            "文献核心信息：{info}\n"
            "已收集的参考文献：{refs}\n\n"
            "请撰写完整的文献综述报告，在正文中引用参考文献编号。"
        )
        report = (prompt | self.llm).invoke({
            "opt_dir": optimized_direction,
            "analysis": analysis,
            "info": extracted_info,
            "refs": references,
        }).content

        full_report = report + "\n\n" + references
        self.log_action("报告撰写完成")
        return full_report

    def act(self, state: dict) -> dict:
        """WriterAgent 统一入口 — 分析 + 优化方向 + 撰写报告。"""
        extracted_info = state.get("extracted_info", "")
        initial_direction = state.get("initial_direction", "")

        analysis = self.comprehensive_analysis(extracted_info)
        optimized = self.optimize_direction(initial_direction, analysis)
        report = self.write_report(optimized, analysis, extracted_info)

        return {
            "analysis_result": analysis,
            "optimized_direction": optimized,
            "final_report": report,
            "citations": self.citation_tracker.get_all(),
            "agent_actions": self.collect_actions(),
        }
