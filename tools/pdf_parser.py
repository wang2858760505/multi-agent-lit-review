"""
PDF 下载与解析工具 — 从 Arxiv 下载 PDF 并调用 Grobid 提取结构化信息。
"""
import os
import time
import logging
import urllib.request
import urllib.error
from typing import Dict, List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_community.document_loaders.generic import GenericLoader
from langchain_community.document_loaders.parsers.grobid import GrobidParser
from langchain_core.language_models import BaseChatModel

from config import Settings
from utils.exceptions import PDFDownloadError, GrobidParseError


class PDFParserTool:
    """并发下载 PDF 并通过 Grobid 解析，提取关键信息。"""

    def __init__(self, settings: Settings, logger: logging.Logger) -> None:
        self.settings = settings
        self.logger = logger

    def parse_papers(
        self,
        papers: List[Dict],
        llm: BaseChatModel,
    ) -> Tuple[str, List[str]]:
        """
        并发解析多篇论文，返回 (汇总提取信息, 引用键列表)。
        失败时降级为仅使用摘要。
        """
        os.makedirs(self.settings.temp_pdf_dir, exist_ok=True)
        results: List[str] = []
        citations: List[str] = []

        with ThreadPoolExecutor(max_workers=self.settings.pdf_download_workers) as executor:
            futures = {
                executor.submit(self._parse_single, idx, paper, llm): idx
                for idx, paper in enumerate(papers)
            }
            # 按索引排序以保证输出顺序
            indexed: Dict[int, Tuple[str, str | None]] = {}
            for future in as_completed(futures):
                idx = futures[future]
                try:
                    indexed[idx] = future.result()
                except Exception as e:
                    self.logger.error("论文 #%d 解析异常: %s", idx, e)
                    paper = papers[idx]
                    indexed[idx] = (
                        f"【标题】{paper.get('title', 'Unknown')}\n"
                        f"解析失败，仅参考摘要：{paper.get('summary', '')}\n",
                        None,
                    )

            for idx in sorted(indexed.keys()):
                text, _ = indexed[idx]
                results.append(text)

        return "\n\n".join(results)

    def _parse_single(
        self, idx: int, paper: Dict, llm: BaseChatModel
    ) -> Tuple[str, str | None]:
        """下载并解析单篇论文。"""
        pdf_path = os.path.join(self.settings.temp_pdf_dir, f"paper_{idx}.pdf")

        try:
            content = self._download_and_parse(pdf_path, paper)
        except (PDFDownloadError, GrobidParseError) as e:
            self.logger.warning("论文 #%d (%s) 降级处理: %s", idx, paper.get("title", "")[:30], e)
            return (
                f"【标题】{paper.get('title', 'Unknown')}\n"
                f"无法获取全文，仅参考摘要：{paper.get('summary', '')}\n",
                None,
            )

        # 用 LLM 提取关键信息
        from langchain_core.prompts import PromptTemplate

        prompt = PromptTemplate.from_template(
            "请阅读以下论文解析内容，提取：1.研究方法 2.数据集 3.核心发现 4.未来工作。\n"
            "论文内容：{content}"
        )
        chain = prompt | llm
        ext = chain.invoke({"content": content[:4000]}).content
        return f"【标题】{paper['title']}\n{ext}", None

    def _download_and_parse(self, pdf_path: str, paper: Dict) -> str:
        """下载 PDF 并用 Grobid 解析，返回全文文本。"""
        self._download_pdf(paper, pdf_path)
        time.sleep(self.settings.pdf_download_delay)

        try:
            loader = GenericLoader.from_filesystem(
                self.settings.temp_pdf_dir,
                glob=os.path.basename(pdf_path),
                parser=GrobidParser(segment_sentences=False),
            )
            docs = loader.load()
            if not docs:
                raise GrobidParseError("Grobid 解析结果为空")
            return "\n".join([doc.page_content for doc in docs])
        except Exception as e:
            raise GrobidParseError(str(e)) from e

    def _download_pdf(self, paper: Dict, pdf_path: str) -> None:
        """下载单篇 PDF，使用规范 URL 构造。"""
        # 用 entry_id 构造规范的 PDF URL，而不是简单拼接 .pdf
        entry_id = paper.get("entry_id", "")
        if entry_id:
            # entry_id 格式如 "http://arxiv.org/abs/2401.00001"
            arxiv_id = entry_id.split("/")[-1]
            url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        else:
            url = paper.get("pdf_url", "")
            if url.startswith("http://"):
                url = url.replace("http://", "https://")
            if not url.endswith(".pdf"):
                url += ".pdf"

        self.logger.info("下载: %s ...", paper.get("title", "")[:40])

        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; litreview-bot/1.0)"},
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as response, \
                 open(pdf_path, "wb") as out_file:
                out_file.write(response.read())
        except urllib.error.HTTPError as e:
            raise PDFDownloadError(f"HTTP {e.code}: {e.reason}") from e
        except urllib.error.URLError as e:
            raise PDFDownloadError(f"连接失败: {e.reason}") from e
