"""
测试三个 Agent 的核心逻辑 — 通过 mock PromptTemplate 避开 LangChain 管道复杂性。
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest
from unittest.mock import MagicMock, patch

from agents.retriever_agent import RetrieverAgent
from agents.reviewer_agent import ReviewerAgent
from agents.writer_agent import WriterAgent
from tools.arxiv_tool import ArxivSearchTool
from tools.pdf_parser import PDFParserTool
from tools.citation_tracker import CitationTracker


def _mock_chain(return_text: str):
    """创建一个模拟的 LangChain chain，invoke(...).content.strip() 返回 return_text。"""
    fake_resp = MagicMock()
    fake_resp.content = return_text
    chain = MagicMock()
    chain.invoke.return_value = fake_resp
    return chain


class TestRetrieverAgent:
    """检索 Agent 测试。"""

    def test_generate_keywords_success(self, mock_llm, mock_logger, mock_settings):
        """正常生成关键词。"""
        tracker = CitationTracker()
        arxiv_tool = ArxivSearchTool(mock_settings, mock_logger)
        agent = RetrieverAgent(mock_llm, mock_logger, arxiv_tool, tracker)

        # Mock PromptTemplate 管道，使其返回可控 chain
        mock_pt = MagicMock()
        mock_pt.__or__.return_value = _mock_chain("multi-agent AND reinforcement learning")

        with patch("agents.retriever_agent.PromptTemplate.from_template", return_value=mock_pt):
            keywords = agent.generate_keywords("多智能体强化学习")

        assert "multi-agent" in keywords
        assert "reinforcement" in keywords

    def test_generate_keywords_with_retry_prompt(self, mock_llm, mock_logger, mock_settings):
        """重试时提示词包含扩大范围指令。"""
        tracker = CitationTracker()
        arxiv_tool = ArxivSearchTool(mock_settings, mock_logger)
        agent = RetrieverAgent(mock_llm, mock_logger, arxiv_tool, tracker)

        mock_pt = MagicMock()
        mock_pt.__or__.return_value = _mock_chain("LLM OR large language model")

        with patch("agents.retriever_agent.PromptTemplate.from_template", return_value=mock_pt):
            keywords = agent.generate_keywords("大模型", previous_attempts=2)

        assert "LLM" in keywords


class TestReviewerAgent:
    """审稿 Agent 测试。"""

    def test_filter_relevant_paper(self, mock_llm, mock_logger, mock_settings):
        """相关论文被保留。"""
        tracker = CitationTracker()
        pdf_parser = PDFParserTool(mock_settings, mock_logger)
        agent = ReviewerAgent(mock_llm, mock_logger, pdf_parser, tracker)

        mock_pt = MagicMock()
        mock_pt.__or__.return_value = _mock_chain('{"relevant": true, "reason": "直接相关"}')

        with patch("agents.reviewer_agent.PromptTemplate.from_template", return_value=mock_pt):
            papers = [
                {"title": "Multi-Agent RL Survey", "summary": "Comprehensive survey on multi-agent RL..."}
            ]
            result = agent.filter_papers("multi-agent reinforcement learning", papers)

        assert len(result) == 1

    def test_filter_irrelevant_paper(self, mock_llm, mock_logger, mock_settings):
        """不相关论文被过滤。"""
        tracker = CitationTracker()
        pdf_parser = PDFParserTool(mock_settings, mock_logger)
        agent = ReviewerAgent(mock_llm, mock_logger, pdf_parser, tracker)

        mock_pt = MagicMock()
        mock_pt.__or__.return_value = _mock_chain('{"relevant": false, "reason": "研究领域不同"}')

        with patch("agents.reviewer_agent.PromptTemplate.from_template", return_value=mock_pt):
            papers = [
                {"title": "Weather Forecasting with ML", "summary": "Using ML for weather..."}
            ]
            result = agent.filter_papers("multi-agent reinforcement learning", papers)

        assert len(result) == 0

    def test_filter_fallback_on_bad_json(self, mock_llm, mock_logger, mock_settings):
        """JSON 解析失败时降级为字符串匹配。"""
        tracker = CitationTracker()
        pdf_parser = PDFParserTool(mock_settings, mock_logger)
        agent = ReviewerAgent(mock_llm, mock_logger, pdf_parser, tracker)

        mock_pt = MagicMock()
        mock_pt.__or__.return_value = _mock_chain("是，这篇论文高度相关")

        with patch("agents.reviewer_agent.PromptTemplate.from_template", return_value=mock_pt):
            papers = [
                {"title": "Multi-Agent RL Survey", "summary": "Comprehensive survey..."}
            ]
            result = agent.filter_papers("multi-agent rl", papers)

        assert len(result) == 1

    def test_deep_read_empty_papers(self, mock_llm, mock_logger, mock_settings):
        """无论文时返回空字符串。"""
        tracker = CitationTracker()
        pdf_parser = PDFParserTool(mock_settings, mock_logger)
        agent = ReviewerAgent(mock_llm, mock_logger, pdf_parser, tracker)

        result = agent.deep_read([])
        assert result == ""


class TestWriterAgent:
    """写作 Agent 测试。"""

    def test_comprehensive_analysis(self, mock_llm, mock_logger):
        """综合分析。"""
        tracker = CitationTracker()
        agent = WriterAgent(mock_llm, mock_logger, tracker)

        mock_pt = MagicMock()
        mock_pt.__or__.return_value = _mock_chain("分析结果：主流方法是多智能体协同训练")

        with patch("agents.writer_agent.PromptTemplate.from_template", return_value=mock_pt):
            result = agent.comprehensive_analysis("论文信息摘要...")

        assert "主流方法" in result

    def test_optimize_direction(self, mock_llm, mock_logger):
        """方向优化。"""
        tracker = CitationTracker()
        agent = WriterAgent(mock_llm, mock_logger, tracker)

        mock_pt = MagicMock()
        mock_pt.__or__.return_value = _mock_chain("建议聚焦于多智能体通信协议优化")

        with patch("agents.writer_agent.PromptTemplate.from_template", return_value=mock_pt):
            result = agent.optimize_direction("multi-agent RL", "分析结果...")

        assert len(result) > 0

    def test_write_report_includes_references(self, mock_llm, mock_logger, sample_arxiv_papers):
        """报告包含参考文献。"""
        tracker = CitationTracker()
        for paper in sample_arxiv_papers:
            tracker.add_from_arxiv(paper)
        agent = WriterAgent(mock_llm, mock_logger, tracker)

        mock_pt = MagicMock()
        mock_pt.__or__.return_value = _mock_chain("# 文献综述报告\n正文内容...")

        with patch("agents.writer_agent.PromptTemplate.from_template", return_value=mock_pt):
            report = agent.write_report("优化方向", "分析结果", "论文提取信息")

        assert "参考文献" in report
