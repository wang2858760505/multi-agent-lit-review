"""
测试 CitationTracker。
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.citation_tracker import CitationTracker


class TestCitationTracker:
    """引用追踪器测试。"""

    def test_add_from_arxiv_creates_entry(self, sample_arxiv_papers):
        """测试从 arxiv 结果添加引用。"""
        tracker = CitationTracker()
        paper = sample_arxiv_papers[0]
        key = tracker.add_from_arxiv(paper)

        assert key.startswith("[ref:")
        all_citations = tracker.get_all()
        assert len(all_citations) == 1
        assert all_citations[0]["title"] == paper["title"]

    def test_deduplicate_same_paper(self, sample_arxiv_papers):
        """测试同一篇论文不重复添加。"""
        tracker = CitationTracker()
        paper = sample_arxiv_papers[0]

        tracker.add_from_arxiv(paper)
        tracker.add_from_arxiv(paper)  # 重复添加

        assert len(tracker.get_all()) == 1

    def test_format_references_markdown(self, sample_arxiv_papers):
        """测试 Markdown 格式输出。"""
        tracker = CitationTracker()
        for paper in sample_arxiv_papers:
            tracker.add_from_arxiv(paper)

        output = tracker.format_references()
        assert "## 参考文献" in output
        assert "Multi-Agent" in output
        assert "Large Language Models" in output

    def test_format_references_empty(self):
        """测试无引用时的输出。"""
        tracker = CitationTracker()
        output = tracker.format_references()
        assert "无参考文献" in output

    def test_add_from_filtered(self):
        """测试从筛选后的论文添加引用。"""
        tracker = CitationTracker()
        paper = {
            "entry_id": "http://arxiv.org/abs/2401.00099",
            "title": "Test Filtered Paper",
            "authors": "Alice, Bob",
            "published": "2024-03-15",
            "pdf_url": "https://arxiv.org/pdf/2401.00099",
        }
        key = tracker.add_from_filtered(paper)
        assert key.startswith("[ref:")

        all_citations = tracker.get_all()
        assert len(all_citations) == 1
        assert all_citations[0]["authors"] == "Alice, Bob"
        assert all_citations[0]["year"] == "2024"
