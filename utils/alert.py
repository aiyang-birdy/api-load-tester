"""Threshold alert checking with rich table output."""
from rich.console import Console
from rich.table import Table
from rich.style import Style
from rich.text import Text


class ThresholdAlert:
    def __init__(self, thresholds: dict):
        self.thresholds = thresholds

    def check(self, aggregate: dict) -> list[dict]:
        """Check aggregate stats against thresholds. Return list of alert dicts."""
        alerts = []

        checks = [
            ("p99_latency_ms", "p99_ms", "P99 Latency (ms)", "<= {}ms"),
            ("p90_latency_ms", "p90_ms", "P90 Latency (ms)", "<= {}ms"),
            ("error_rate_pct", "error_rate_pct", "Error Rate (%)", "<= {}%"),
            ("min_rps", "rps", "RPS", ">= {}"),
        ]

        for thresh_key, stat_key, label, fmt in checks:
            if thresh_key not in self.thresholds or not aggregate:
                continue
            threshold_val = self.thresholds[thresh_key]
            actual_val = aggregate.get(stat_key, 0)

            if thresh_key == "min_rps":
                passed = actual_val >= threshold_val
            else:
                passed = actual_val <= threshold_val

            alerts.append({
                "metric": label,
                "threshold": threshold_val,
                "actual": actual_val,
                "passed": passed,
            })

        return alerts

    def print_summary(self, alerts: list[dict]) -> None:
        """Print alert results as a rich table with red highlighting for failures."""
        console = Console()
        table = Table(title="Threshold Check Results", title_style="bold blue")
        table.add_column("Metric", style="cyan")
        table.add_column("Threshold", justify="right")
        table.add_column("Actual", justify="right")
        table.add_column("Status", justify="center")

        for alert in alerts:
            status_text = Text("PASS", style=Style(color="green", bold=True))
            status_bg = "green"
            if not alert["passed"]:
                status_text = Text("FAIL", style=Style(color="red", bold=True))
                status_bg = "red"

            threshold_str = f"{alert['threshold']}"
            actual_str = f"{alert['actual']}"

            table.add_row(
                alert["metric"],
                f"≤ {threshold_str}" if alert["metric"] != "RPS" else f"≥ {threshold_str}",
                actual_str,
                status_text,
            )

        console.print(table)

        # Print summary
        failed = [a for a in alerts if not a["passed"]]
        if failed:
            console.print(f"\n[red bold]{len(failed)} threshold(s) exceeded![/]")
            for a in failed:
                console.print(f"  ❌ {a['metric']}: {a['actual']} (threshold: {a['threshold']})")
        else:
            console.print(f"\n[green bold]All {len(alerts)} thresholds passed![/]")
