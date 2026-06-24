"""
全局状态定义 — 所有 Agent 共享的状态 Schema。
"""
from typing import TypedDict, List, Dict


class Citation(TypedDict):
    """单篇文献的引用信息。"""
    entry_id: str
    title: str
    authors: str          # "Author1, Author2"
    year: str             # "2024"
    url: str


class AgentAction(TypedDict):
    """Agent 执行日志条目。"""
    agent: str            # Agent 名称
    action: str           # 动作描述
    timestamp: str        # ISO 时间戳


class ResearchState(TypedDict):
    """文献综述系统的全局状态。"""
    # 用户输入
    initial_direction: str

    # RetrieverAgent 输出
    search_keywords: str
    arxiv_results: List[Dict]       # raw arxiv search results

    # ReviewerAgent 输出
    filtered_papers: List[Dict]     # 经筛选的强相关文献
    extracted_info: str             # Grobid 精读后提取的关键信息汇总

    # WriterAgent 输出
    analysis_result: str            # 综合分析结果
    optimized_direction: str        # 优化后的研究方向
    final_report: str               # 最终文献综述报告

    # 流程控制
    search_attempts: int            # 搜索重试次数

    # 追踪
    citations: List[Citation]       # 累积的引用列表
    agent_actions: List[AgentAction]  # Agent 活动日志
    errors: List[dict]              # 非致命错误记录
