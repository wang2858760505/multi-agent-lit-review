"""
测试条件边逻辑。
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from graph.conditions import should_continue_search


class TestConditions:
    """条件边逻辑测试。"""

    def test_retry_when_few_results(self, mock_settings):
        """结果不足且未达重试上限 → 重新生成关键词。"""
        state = {"arxiv_results": [{}] * 2, "search_attempts": 1}  # 2 < min=3
        result = should_continue_search(state, mock_settings)
        assert result == "generate_keywords"

    def test_proceed_when_enough_results(self, mock_settings):
        """结果充足 → 进入筛选阶段。"""
        state = {"arxiv_results": [{}] * 5, "search_attempts": 1}  # 5 >= min=3
        result = should_continue_search(state, mock_settings)
        assert result == "filter_papers"

    def test_proceed_even_with_zero_results_at_max_retries(self, mock_settings):
        """零结果但已达重试上限 → 不再重试（避免死循环）。"""
        state = {"arxiv_results": [], "search_attempts": 2}  # 已达 max=2
        result = should_continue_search(state, mock_settings)
        assert result == "filter_papers"
