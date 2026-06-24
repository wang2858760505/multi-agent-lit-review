"""
共享测试 Fixtures — 提供 mock 对象给所有测试使用。
"""
import os
import sys
import datetime
import pytest
from unittest.mock import MagicMock

# 确保项目根目录在 sys.path 中
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class FakeLLMResponse:
    """模拟 LangChain LLM 返回的响应对象。"""
    def __init__(self, content: str):
        self.content = content


@pytest.fixture
def mock_settings():
    """返回用于测试的配置对象。"""
    from config import Settings
    return Settings(
        dashscope_api_key="test-key",
        arxiv_max_results=5,
        min_arxiv_results=3,
        max_search_retries=2,
        llm_model="qwen-max",
        llm_temperature=0.0,
        log_level="DEBUG",
        temp_pdf_dir="./test_temp_pdfs",
        pdf_download_workers=1,
        pdf_download_delay=0,
    )


@pytest.fixture
def mock_llm():
    """
    Mock LLM — 返回可控的假响应。
    在测试中先 mock_llm.invoke.return_value = FakeLLMResponse("...") 再调用 agent 方法。
    """
    mock = MagicMock()
    return mock


@pytest.fixture
def mock_logger():
    """返回一个静默的 logger。"""
    import logging
    logger = logging.getLogger("test_litreview")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())
    return logger


class MockAuthor:
    """模拟 arxiv 返回的 author 对象，有 .name 属性返回字符串。"""
    def __init__(self, name: str):
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def __repr__(self):
        return self._name


@pytest.fixture
def sample_arxiv_papers():
    """返回模拟的 arxiv 搜索结果。"""
    return [
        {
            "entry_id": "http://arxiv.org/abs/2401.00001",
            "title": "Multi-Agent Reinforcement Learning for Robot Control",
            "summary": "This paper proposes a novel multi-agent RL approach...",
            "pdf_url": "https://arxiv.org/pdf/2401.00001",
            "authors": [MockAuthor("Smith"), MockAuthor("Jones")],
            "published": datetime.datetime(2024, 1, 1),
        },
        {
            "entry_id": "http://arxiv.org/abs/2401.00002",
            "title": "Large Language Models for Code Generation",
            "summary": "We investigate the use of LLMs in automated code generation...",
            "pdf_url": "https://arxiv.org/pdf/2401.00002",
            "authors": [MockAuthor("Chen"), MockAuthor("Li")],
            "published": datetime.datetime(2024, 1, 2),
        },
        {
            "entry_id": "http://arxiv.org/abs/2401.00003",
            "title": "Deep Learning for Image Classification",
            "summary": "This paper surveys deep learning methods for image classification...",
            "pdf_url": "https://arxiv.org/pdf/2401.00003",
            "authors": [MockAuthor("Wang")],
            "published": datetime.datetime(2024, 1, 3),
        },
    ]


@pytest.fixture
def base_state():
    """返回测试用的基础状态。"""
    return {
        "initial_direction": "multi-agent reinforcement learning",
        "search_keywords": "",
        "arxiv_results": [],
        "filtered_papers": [],
        "extracted_info": "",
        "analysis_result": "",
        "optimized_direction": "",
        "final_report": "",
        "search_attempts": 0,
        "citations": [],
        "agent_actions": [],
        "errors": [],
    }
