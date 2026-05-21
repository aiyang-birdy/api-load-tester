#!/usr/bin/env python3
"""
一键运行性能测试并生成报告

用法:
  python run_load_test.py                          # 默认参数
  python run_load_test.py --users 20 --duration 60s
  python run_load_test.py --host https://xxx.com --users 5
"""
import argparse
import os
import sys
from pathlib import Path
from datetime import datetime

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress

from config import settings
from reports.generator import ReportGenerator
from utils.stats_analyzer import StatsAnalyzer
from utils.alert import ThresholdAlert


def main():
    parser = argparse.ArgumentParser(description="API Load Testing Tool")
    parser.add_argument("--users", type=int, default=settings.DEFAULT_USERS, help=f"Concurrent users (default: {settings.DEFAULT_USERS})")
    parser.add_argument("--spawn-rate", type=int, default=settings.DEFAULT_SPAWN_RATE, help=f"Spawn rate (users/s, default: {settings.DEFAULT_SPAWN_RATE})")
    parser.add_argument("--duration", type=str, default=settings.DEFAULT_DURATION, help=f"Test duration (default: {settings.DEFAULT_DURATION})")
    parser.add_argument("--host", type=str, default=settings.BASE_URL, help=f"Target host (default: {settings.BASE_URL})")
    parser.add_argument("--output", type=str, default="reports/output", help="Output directory (default: reports/output)")
    args = parser.parse_args()

    console = Console()

    # 1. 启动 Banner
    banner_text = f"""
  🚀 API Load Tester

  Target:   {args.host}
  Users:    {args.users}
  Spawn:    {args.spawn_rate} /s
  Duration: {args.duration}
  Output:   {args.output}
    """
    console.print(Panel(banner_text, style="bold blue", title="[bold]Load Test Config"/"))

    # 2. 运行 Locust
    generator = ReportGenerator(output_dir=args.output)
    console.print("\n[bold cyan]Step 1/3:[/] Running Locust headless...", end="")
    run_info = generator.run_locust(
        users=args.users,
        spawn_rate=args.spawn_rate,
        duration=args.duration,
        host=args.host,
    )
    console.print(f" done ({run_info['duration_s']}s)")

    if run_info["exit_code"] != 0 and not os.path.exists(run_info["stats_csv"]):
        console.print(f"[red]Locust failed with exit code {run_info['exit_code']}[/]")
        if run_info["stderr"]:
            console.print(f"[dim]{run_info['stderr']}[/]")
        sys.exit(1)

    # 3. 分析结果
    console.print("[bold cyan]Step 2/3:[/] Analyzing results...", end="")
    analyzer = StatsAnalyzer(run_info["stats_csv"], run_info["history_csv"])
    loaded = analyzer.load()
    if not loaded:
        console.print("[red]Failed to load CSV results![/]")
        sys.exit(1)
    console.print(" done")

    aggregate = analyzer.get_aggregate()
    summary = analyzer.get_summary()

    console.print(f"\n[bold]Requests: {aggregate.get('request_count', 0):,}[/]")
    console.print(f"[bold]RPS: {aggregate.get('rps', 0):.2f}[/]")
    console.print(f"[bold]P99: {aggregate.get('p99_ms', 0):.1f}ms[/]")
    console.print(f"[bold]Error Rate: {aggregate.get('error_rate_pct', 0):.2f}%[/]")

    # 4. 阈值告警
    console.print("\n[bold cyan]Step 3/3:[/] Checking thresholds...")
    alert = ThresholdAlert(settings.THRESHOLD)
    alerts = alert.check(aggregate)
    alert.print_summary(alerts)

    # 5. 生成 HTML 报告
    console.print("\n[bold cyan]Generating HTML report...[/]")
    run_info["host"] = args.host
    run_info["users"] = args.users
    run_info["spawn_rate"] = args.spawn_rate
    run_info["duration"] = args.duration

    html = generator.generate_html(analyzer, alerts, run_info)
    report_path = generator.save(html, "report.html")

    console.print(f"\n[bold green]✅ Report saved to: {report_path}[/]")
    console.print(f"   Open in browser: file://{report_path}")


if __name__ == "__main__":
    main()
