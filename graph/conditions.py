"""
条件边逻辑 — 控制图中节点的路由决策。
"""
from config import Settings


def should_continue_search(state: dict, settings: Settings) -> str:
    """
    判断是否需要重新生成关键词并搜索。

    条件：搜索结果 < 最小阈值 且 重试次数 < 上限 → 重新生成关键词
    否则 → 进入筛选阶段
    """
    results_count = len(state.get("arxiv_results", []))
    attempts = state.get("search_attempts", 0)

    if results_count < settings.min_arxiv_results and attempts < settings.max_search_retries:
        return "generate_keywords"

    # 结果不足但已达上限，继续执行（不卡死）
    if results_count == 0:
        return "filter_papers"

    return "filter_papers"
