"""
统一配置管理 — 从 .env 和环境变量读取所有参数。
"""
import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    """应用配置（不可变），所有默认值在这里集中管理。"""

    dashscope_api_key: str = field(
        default_factory=lambda: os.getenv("DASHSCOPE_API_KEY", "")
    )
    grobid_server_url: str = field(
        default_factory=lambda: os.getenv("GROBID_SERVER_URL", "http://localhost:8070")
    )
    llm_model: str = field(
        default_factory=lambda: os.getenv("LLM_MODEL", "qwen-max")
    )
    llm_temperature: float = field(
        default_factory=lambda: float(os.getenv("LLM_TEMPERATURE", "0.3"))
    )
    arxiv_max_results: int = field(
        default_factory=lambda: int(os.getenv("ARXIV_MAX_RESULTS", "10"))
    )
    min_arxiv_results: int = field(
        default_factory=lambda: int(os.getenv("MIN_ARXIV_RESULTS", "5"))
    )
    max_search_retries: int = field(
        default_factory=lambda: int(os.getenv("MAX_SEARCH_RETRIES", "3"))
    )
    log_level: str = field(
        default_factory=lambda: os.getenv("LOG_LEVEL", "INFO")
    )
    log_file: str | None = field(
        default_factory=lambda: os.getenv("LOG_FILE") or None
    )
    temp_pdf_dir: str = "./temp_pdfs"
    pdf_download_workers: int = 4
    pdf_download_delay: float = 1.0

    def validate(self) -> None:
        """启动时校验必要配置，避免运行时才报错。"""
        if not self.dashscope_api_key:
            raise ValueError(
                "DASHSCOPE_API_KEY 未设置。请在 .env 文件或环境变量中配置。"
            )
