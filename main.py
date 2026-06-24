"""
Multi-Agent Literature Review System — 入口模块。

用法：
    python main.py
    python main.py --direction "multi-agent reinforcement learning"
    python main.py --direction "LLM agent" --output report.md
    python main.py --direction "RAG" --no-stream
"""
import argparse
import sys

from config import Settings
from utils.logging_config import setup_logging
from utils.exceptions import ConfigurationError
from graph.builder import build_graph


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Multi-Agent Literature Review System — 自动化文献综述生成"
    )
    parser.add_argument(
        "--direction", type=str, default=None,
        help="研究方向（不提供则交互式输入）",
    )
    parser.add_argument(
        "--stream", action="store_true", default=True,
        help="启用流式输出（默认开启）",
    )
    parser.add_argument(
        "--no-stream", action="store_false", dest="stream",
        help="禁用流式输出，等待最终结果",
    )
    parser.add_argument(
        "--output", type=str, default=None,
        help="将报告保存到指定 Markdown 文件",
    )
    parser.add_argument(
        "--attempts", type=int, default=0,
        help="最大搜索重试次数（默认从配置读取）",
    )
    args = parser.parse_args()

    # 加载配置并验证
    try:
        settings = Settings()
        settings.validate()
    except (ConfigurationError, ValueError) as e:
        print(f"❌ 配置错误: {e}")
        print("请检查 .env 文件或环境变量设置。")
        sys.exit(1)

    logger = setup_logging(settings.log_level, settings.log_file)

    direction = args.direction
    if not direction:
        direction = input("请输入初始研究方向：").strip()
    if not direction:
        print("❌ 研究方向不能为空")
        sys.exit(1)

    # 构建多智能体图
    app = build_graph(settings, logger)
    inputs = {
        "initial_direction": direction,
        "search_attempts": args.attempts,
    }

    print(f"\n🚀 开始运行自动化文献综述系统...\n研究方向: {direction}\n")

    if args.stream:
        # 流式模式：逐步输出各 Agent 的进度
        final_state = None
        for chunk in app.stream(inputs, stream_mode="updates"):
            node_name = list(chunk.keys())[0]
            node_data = chunk[node_name]
            actions = node_data.get("agent_actions", [])
            for action in actions:
                print(f"  [{action['agent']}] {action['action']}")
            # 保存最后的状态
            final_state = {**chunk[node_name]} if node_name == "write_report" else None

        # 从流中收集完整状态
        if final_state:
            report = final_state.get("final_report", "")
        else:
            # 降级：再用 invoke 获取完整结果
            final_state = app.invoke(inputs)
            report = final_state.get("final_report", "")
    else:
        final_state = app.invoke(inputs)
        report = final_state.get("final_report", "")

    print("\n" + "=" * 60)
    print("🎓 最终生成的文献综述报告：\n")
    print(report)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\n✅ 报告已保存到: {args.output}")


if __name__ == "__main__":
    main()
