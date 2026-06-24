"""
自定义异常体系 — 让错误处理精确且可读。
"""


class LiteratureReviewError(Exception):
    """基础异常，所有自定义异常都继承它。"""
    pass


class ConfigurationError(LiteratureReviewError):
    """配置相关错误（如 API Key 缺失）。"""
    pass


class ArxivSearchError(LiteratureReviewError):
    """Arxiv 搜索失败。"""
    pass


class PDFDownloadError(LiteratureReviewError):
    """PDF 下载失败。"""
    pass


class GrobidParseError(LiteratureReviewError):
    """Grobid 解析失败。"""
    pass


class AgentActionError(LiteratureReviewError):
    """Agent 执行动作失败。"""
    pass
