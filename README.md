# Multi-Agent Literature Review System

基于 **LangGraph** 的多智能体自动化文献综述生成系统。三个独立 Agent（检索/审稿/写作）协作，从研究方向出发，自动搜索 Arxiv 文献、筛选、精读并生成结构化学术综述报告。

## 架构图

```mermaid
graph TD
    User["用户输入研究方向"] --> GK["RetrieverAgent<br/>生成搜索关键词"]
    GK --> SA["RetrieverAgent<br/>Arxiv 搜索文献"]
    SA -->|"结果 &lt; 阈值且重试 &lt; 上限"| GK
    SA -->|"结果充足或已达上限"| FP["ReviewerAgent<br/>摘要筛选相关文献"]
    FP --> DR["ReviewerAgent<br/>PDF 下载 + Grobid 精读"]
    DR --> CA["WriterAgent<br/>综合分析（方法/关联/空白）"]
    CA --> OD["WriterAgent<br/>优化研究方向建议"]
    OD --> WR["WriterAgent<br/>撰写综述报告（含引用）"]
    WR --> Report["最终 Markdown 报告"]

    subgraph RetrieverAgent
        GK
        SA
    end
    subgraph ReviewerAgent
        FP
        DR
    end
    subgraph WriterAgent
        CA
        OD
        WR
    end
```

## 项目结构

```
自动文献综述系统/
├── main.py                  # CLI 入口
├── config.py                # 统一配置（.env 驱动）
├── state.py                 # 全局状态 TypedDict
├── agents/                  # 多智能体定义
│   ├── base.py              #   BaseAgent 抽象基类
│   ├── retriever_agent.py   #   检索 Agent
│   ├── reviewer_agent.py    #   审稿 Agent
│   └── writer_agent.py      #   写作 Agent
├── graph/                   # LangGraph 图编排
│   ├── builder.py           #   图构建与编译
│   ├── nodes.py             #   节点适配器
│   └── conditions.py        #   条件边逻辑
├── tools/                   # 工具模块
│   ├── arxiv_tool.py        #   Arxiv API 封装
│   ├── pdf_parser.py        #   PDF 下载 + Grobid 解析
│   └── citation_tracker.py  #   引用追踪器
├── utils/                   # 基础设施
│   ├── exceptions.py        #   自定义异常体系
│   └── logging_config.py    #   日志配置
├── tests/                   # 单元测试（20 个用例）
│   ├── conftest.py          #   共享 fixtures
│   ├── test_arxiv_tool.py
│   ├── test_agents.py
│   ├── test_citation_tracker.py
│   └── test_graph.py
├── .env.example             # 配置模板
├── .gitignore
└── README.md
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置

```bash
cp .env.example .env
# 编辑 .env，填入你的 DashScope API Key
```

**注意**：PDF 精深阅读需要 Grobid 服务。如果你不需要精读功能，可以直接运行。

启动 Grobid（Docker）：

```bash
docker run -d --name grobid -p 8070:8070 lfoppiano/grobid:latest
```

### 3. 运行

```bash
# 交互式运行
python main.py

# 指定研究方向
python main.py --direction "multi-agent reinforcement learning"

# 流式输出（默认开启）
python main.py --direction "large language model agent"

# 非流式输出
python main.py --direction "RAG retrieval" --no-stream

# 保存报告到文件
python main.py --direction "LLM reasoning" --output report.md
```

### 4. 运行测试

```bash
pytest tests/ -v
```

## 三个 Agent 说明

| Agent | 角色 | System Prompt | 核心工具 |
|-------|------|---------------|----------|
| **RetrieverAgent** | 文献检索专家 | 将中文方向转为英文关键词，支持布尔运算；结果不足时自动扩展 | `ArxivSearchTool` |
| **ReviewerAgent** | 学术审稿人 | 用结构化 JSON 判断论文相关性；精读提取方法/数据/发现/未来工作 | `PDFParserTool` (Grobid) |
| **WriterAgent** | 学术写作专家 | 综合分析→方向优化→撰写报告（含引言/综述/空白/未来/引用） | `CitationTracker` |

## 配置参考 (.env)

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DASHSCOPE_API_KEY` | 必填 | 通义千问 API Key |
| `LLM_MODEL` | `qwen-max` | 使用的模型 |
| `LLM_TEMPERATURE` | `0.3` | 生成温度 |
| `ARXIV_MAX_RESULTS` | `10` | 每次搜索最多返回篇数 |
| `MIN_ARXIV_RESULTS` | `5` | 触发重试的最低篇数阈值 |
| `MAX_SEARCH_RETRIES` | `3` | 最大搜索重试次数 |
| `GROBID_SERVER_URL` | `http://localhost:8070` | Grobid 服务地址 |
| `LOG_LEVEL` | `INFO` | 日志级别 |

## 关键设计

### 死循环保护

`ARXIV_MAX_RESULTS >= MIN_ARXIV_RESULTS` 确保关键词优化后有可能达标；`MAX_SEARCH_RETRIES` 上限保证不会无限重试。

### 结构化相关性判断

ReviewerAgent 使用 JSON 结构化输出 `{"relevant": bool, "reason": "..."}` 替代脆弱的字符串匹配，同时保留降级兼容旧格式。

### 引用溯源

CitationTracker 贯穿全流程，从搜索→筛选→精读→报告，每条信息可追溯到原文，最终报告包含完整参考文献列表。

## 技术栈

- **编排框架**: LangGraph (StateGraph + 条件边)
- **LLM 服务**: 通义千问 (qwen-max) via DashScope / LangChain
- **文献检索**: arxiv (官方 Python 库)
- **文档解析**: Grobid (结构化学术 PDF 解析)
- **测试**: pytest + unittest.mock
