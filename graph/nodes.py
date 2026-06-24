"""
图节点适配器 — 将 Agent 方法包装成 LangGraph 节点函数。
每个工厂函数返回一个接受 state 并返回更新 dict 的 callable。
"""
from typing import Callable

from agents.retriever_agent import RetrieverAgent
from agents.reviewer_agent import ReviewerAgent
from agents.writer_agent import WriterAgent


def make_generate_keywords_node(agent: RetrieverAgent) -> Callable:
    """节点：生成搜索关键词。"""
    def node(state: dict) -> dict:
        direction = state.get("initial_direction", "")
        attempts = state.get("search_attempts", 0)
        keywords = agent.generate_keywords(direction, attempts)
        return {
            "search_keywords": keywords,
            "agent_actions": agent.collect_actions(),
        }
    return node


def make_search_arxiv_node(agent: RetrieverAgent) -> Callable:
    """节点：执行 Arxiv 搜索。"""
    def node(state: dict) -> dict:
        keywords = state.get("search_keywords", "")
        papers = agent.search(keywords)
        return {
            "arxiv_results": papers,
            "search_attempts": state.get("search_attempts", 0) + 1,
            "agent_actions": agent.collect_actions(),
        }
    return node


def make_filter_papers_node(agent: ReviewerAgent) -> Callable:
    """节点：筛选强相关文献。"""
    def node(state: dict) -> dict:
        direction = state.get("initial_direction", "")
        papers = state.get("arxiv_results", [])
        filtered = agent.filter_papers(direction, papers)
        return {
            "filtered_papers": filtered,
            "agent_actions": agent.collect_actions(),
        }
    return node


def make_deep_read_node(agent: ReviewerAgent) -> Callable:
    """节点：PDF 精读提取关键信息。"""
    def node(state: dict) -> dict:
        papers = state.get("filtered_papers", [])
        extracted = agent.deep_read(papers)
        return {
            "extracted_info": extracted,
            "agent_actions": agent.collect_actions(),
        }
    return node


def make_analysis_node(agent: WriterAgent) -> Callable:
    """节点：综合分析文献。"""
    def node(state: dict) -> dict:
        info = state.get("extracted_info", "")
        result = agent.comprehensive_analysis(info)
        return {
            "analysis_result": result,
            "agent_actions": agent.collect_actions(),
        }
    return node


def make_optimize_node(agent: WriterAgent) -> Callable:
    """节点：优化研究方向。"""
    def node(state: dict) -> dict:
        initial = state.get("initial_direction", "")
        analysis = state.get("analysis_result", "")
        result = agent.optimize_direction(initial, analysis)
        return {
            "optimized_direction": result,
            "agent_actions": agent.collect_actions(),
        }
    return node


def make_write_report_node(agent: WriterAgent) -> Callable:
    """节点：撰写最终综述报告。"""
    def node(state: dict) -> dict:
        optimized = state.get("optimized_direction", "")
        analysis = state.get("analysis_result", "")
        info = state.get("extracted_info", "")
        report = agent.write_report(optimized, analysis, info)
        return {
            "final_report": report,
            "citations": agent.citation_tracker.get_all(),
            "agent_actions": agent.collect_actions(),
        }
    return node
