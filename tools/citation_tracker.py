"""
引用追踪器 — 贯穿全流程记录文献引用，保证综述可溯源。
"""
from typing import Dict, List
from state import Citation


class CitationTracker:
    """累积引用，支持生成学术格式的参考文献列表。"""

    def __init__(self) -> None:
        self._citations: Dict[str, Citation] = {}

    def add_from_arxiv(self, paper: dict) -> str:
        """从 arxiv 搜索结果添加引用，返回引用键如 [Author2024]"""
        key = self._make_key(paper)
        if key not in self._citations:
            authors = ", ".join(
                [a.name for a in paper.get("authors", [])]
                if hasattr(paper.get("authors", []), "__iter__") and not isinstance(paper.get("authors", ""), str)
                else []
            )
            year = self._extract_year(paper)
            self._citations[key] = Citation(
                entry_id=paper.get("entry_id", ""),
                title=paper.get("title", "Unknown Title"),
                authors=authors or "Unknown",
                year=year,
                url=paper.get("pdf_url", ""),
            )
        return key

    def add_from_filtered(self, paper: dict) -> str:
        """从已筛选的论文添加引用。"""
        key = self._make_key(paper)
        if key not in self._citations:
            authors = paper.get("authors", "Unknown")
            if isinstance(authors, list):
                authors = ", ".join(authors)
            year = self._extract_year(paper)
            self._citations[key] = Citation(
                entry_id=paper.get("entry_id", ""),
                title=paper.get("title", "Unknown Title"),
                authors=str(authors),
                year=year,
                url=paper.get("pdf_url", ""),
            )
        return key

    def get_all(self) -> List[Citation]:
        """返回所有已注册引用。"""
        return list(self._citations.values())

    def format_references(self) -> str:
        """生成 Markdown 格式的参考文献列表。"""
        if not self._citations:
            return "（无参考文献）"
        lines = ["## 参考文献\n"]
        for i, (key, cit) in enumerate(self._citations.items(), 1):
            lines.append(
                f"[{i}] {cit['authors']} ({cit['year']}). "
                f"*{cit['title']}*. {cit['url']}"
            )
        return "\n".join(lines)

    def _make_key(self, paper: dict) -> str:
        """生成唯一引用键。"""
        title = paper.get("title", "Unknown")
        slug = title[:30].replace(" ", "").replace("\n", "")
        return f"[ref:{slug}]"

    @staticmethod
    def _extract_year(paper: dict) -> str:
        published = paper.get("published", "")
        if hasattr(published, "isoformat"):
            return published.isoformat()[:4]
        if isinstance(published, str) and len(published) >= 4:
            return published[:4]
        return "n.d."
