"""
Arxiv 搜索工具 — 封装 arxiv 原生客户端，统一错误处理。
"""
import logging
from typing import Dict, List

import arxiv as arxiv_lib

from config import Settings
from utils.exceptions import ArxivSearchError


class ArxivSearchTool:
    """封装 Arxiv API 搜索，支持重试和速率控制。"""

    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        self.settings = settings
        self.logger = logger
        self.client = arxiv_lib.Client()

    def search(self, query: str) -> List[Dict]:
        """执行搜索，返回结构化结果列表。"""
        self.logger.info("正在搜索 Arxiv: %s (max_results=%d)",
                         query, self.settings.arxiv_max_results)

        search = arxiv_lib.Search(
            query=query,
            max_results=self.settings.arxiv_max_results,
            sort_by=arxiv_lib.SortCriterion.Relevance,
        )

        results: List[Dict] = []
        try:
            for r in self.client.results(search):
                results.append({
                    "entry_id": r.entry_id,
                    "title": r.title,
                    "summary": r.summary,
                    "pdf_url": r.pdf_url,
                    "authors": r.authors,
                    "published": r.published,
                })
        except Exception as e:
            self.logger.error("Arxiv 搜索失败: %s", e)
            raise ArxivSearchError(str(e)) from e

        self.logger.info("Arxiv 搜索返回 %d 篇文献", len(results))
        return results
