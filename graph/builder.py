"""
图构建器 — 组装 StateGraph，注入 Agent 实例和配置。
"""
import logging
from functools import partial

from langgraph.graph import StateGraph, END
from langchain_community.chat_models import ChatTongyi

from config import Settings
from state import ResearchState
from tools.arxiv_tool import ArxivSearchTool
from tools.pdf_parser import PDFParserTool
from tools.citation_tracker import CitationTracker
from agents.retriever_agent import RetrieverAgent
from agents.reviewer_agent import ReviewerAgent
from agents.writer_agent import WriterAgent
from graph.nodes import (
    make_generate_keywords_node,
    make_search_arxiv_node,
    make_filter_papers_node,
    make_deep_read_node,
    make_analysis_node,
    make_optimize_node,
    make_write_report_node,
)
from graph.conditions import should_continue_search


def build_graph(settings: Settings, logger: logging.Logger) -> StateGraph:
    """构建并编译多智能体文献综述图。"""

    # --- 初始化 LLM ---
    llm = ChatTongyi(model=settings.llm_model, temperature=settings.llm_temperature)

    # --- 初始化工具 ---
    arxiv_tool = ArxivSearchTool(settings, logger)
    pdf_parser = PDFParserTool(settings, logger)
    citation_tracker = CitationTracker()

    # --- 初始化 Agent（共享 citation_tracker）---
    retriever = RetrieverAgent(llm, logger, arxiv_tool, citation_tracker)
    reviewer = ReviewerAgent(llm, logger, pdf_parser, citation_tracker)
    writer = WriterAgent(llm, logger, citation_tracker)

    # --- 构建图 ---
    workflow = StateGraph(ResearchState)

    # 添加 7 个节点
    workflow.add_node("generate_keywords", make_generate_keywords_node(retriever))
    workflow.add_node("search_arxiv", make_search_arxiv_node(retriever))
    workflow.add_node("filter_papers", make_filter_papers_node(reviewer))
    workflow.add_node("deep_read", make_deep_read_node(reviewer))
    workflow.add_node("comprehensive_analysis", make_analysis_node(writer))
    workflow.add_node("optimize_direction", make_optimize_node(writer))
    workflow.add_node("write_report", make_write_report_node(writer))

    # 设置入口
    workflow.set_entry_point("generate_keywords")

    # 主链路
    workflow.add_edge("generate_keywords", "search_arxiv")

    # 条件边：搜索结果不足时重试
    workflow.add_conditional_edges(
        "search_arxiv",
        partial(should_continue_search, settings=settings),
        {
            "generate_keywords": "generate_keywords",
            "filter_papers": "filter_papers",
        },
    )

    workflow.add_edge("filter_papers", "deep_read")
    workflow.add_edge("deep_read", "comprehensive_analysis")
    workflow.add_edge("comprehensive_analysis", "optimize_direction")
    workflow.add_edge("optimize_direction", "write_report")
    workflow.add_edge("write_report", END)

    logger.info("多智能体文献综述图构建完成")
    return workflow.compile()
