"""
测试 ArxivSearchTool。
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import MagicMock, patch
from tools.arxiv_tool import ArxivSearchTool
from utils.exceptions import ArxivSearchError


class TestArxivSearchTool:
    """Arxiv 搜索工具测试。"""

    def test_search_returns_papers(self, mock_settings, mock_logger):
        """测试正常搜索返回结构化结果。"""
        tool = ArxivSearchTool(mock_settings, mock_logger)

        fake_result = MagicMock()
        fake_result.entry_id = "http://arxiv.org/abs/2401.00001"
        fake_result.title = "Test Paper"
        fake_result.summary = "A test paper abstract."
        fake_result.pdf_url = "https://arxiv.org/pdf/2401.00001"
        fake_result.authors = [MagicMock(name="Alice")]
        fake_result.published = None

        with patch.object(tool.client, "results", return_value=[fake_result]):
            papers = tool.search("test query")

        assert len(papers) == 1
        assert papers[0]["entry_id"] == "http://arxiv.org/abs/2401.00001"
        assert papers[0]["title"] == "Test Paper"

    def test_search_handles_network_error(self, mock_settings, mock_logger):
        """测试网络错误时抛出 ArxivSearchError。"""
        tool = ArxivSearchTool(mock_settings, mock_logger)

        with patch.object(tool.client, "results", side_effect=ConnectionError("timeout")):
            with pytest.raises(ArxivSearchError, match="timeout"):
                tool.search("test query")

    def test_max_results_from_config(self, mock_settings, mock_logger):
        """测试 max_results 从配置读取。"""
        tool = ArxivSearchTool(mock_settings, mock_logger)
        assert tool.settings.arxiv_max_results == 5
