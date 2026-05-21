"""Run Locust headless, collect CSV results, and generate HTML report."""
import os
import subprocess
import time
import shutil
from datetime import datetime
from pathlib import Path
from jinja2 import Environment, FileSystemLoader


class ReportGenerator:
    def __init__(self, output_dir: str = "reports/output"):
        self.output_dir = Path(output_dir).resolve()
        self.csv_prefix = "locust"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def run_locust(self, users: int, spawn_rate: int, duration: str, host: str) -> dict:
        """Run Locust in headless mode and collect CSV results."""
        base_name = f"locust_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        csv_path = str(self.output_dir / base_name)
        project_dir = Path(__file__).resolve().parents[2]
        locustfile = str(project_dir / "load_tests" / "locustfile.py")

        cmd = [
            "locust",
            "-f", locustfile,
            "--headless",
            "-u", str(users),
            "-r", str(spawn_rate),
            "-t", duration,
            "--host", host,
            "--csv", csv_path,
            "--print-stats",
        ]

        start_time = time.time()
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=str(project_dir),
            timeout=600,
        )
        elapsed = time.time() - start_time

        # Locust --csv creates files like locust_stats.csv, locust_stats_history.csv
        stats_csv = csv_path + "_stats.csv"
        history_csv = csv_path + "_stats_history.csv"

        # If files weren't created, try checking the output directory
        if not os.path.exists(stats_csv):
            # Fallback: look for any matching CSV
            found = list(self.output_dir.glob("*_stats.csv"))
            if found:
                stats_csv = str(found[-1])
                history_csv = stats_csv.replace("_stats.csv", "_stats_history.csv")

        return {
            "exit_code": result.returncode,
            "duration_s": round(elapsed, 1),
            "stats_csv": stats_csv,
            "history_csv": history_csv,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "csv_prefix": csv_path,
        }

    def generate_html(self, stats_analyzer, alerts: list, run_info: dict) -> str:
        """Render Jinja2 template with stats, alerts, and trend images."""
        template_dir = Path(__file__).resolve().parent
        env = Environment(loader=FileSystemLoader(template_dir))
        template = env.get_template("template.html")

        aggregate = stats_analyzer.get_aggregate()
        summary = stats_analyzer.get_summary()

        rps_img = stats_analyzer.plot_rps_trend(str(self.output_dir / "rps_trend.png"))
        latency_img = stats_analyzer.plot_latency_trend(str(self.output_dir / "latency_trend.png"))

        failed_alerts = [a for a in alerts if not a.get("passed", True)]

        context = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "host": run_info.get("host", "N/A"),
            "users": run_info.get("users", "N/A"),
            "spawn_rate": run_info.get("spawn_rate", "N/A"),
            "duration": run_info.get("duration", "N/A"),
            "duration_s": run_info.get("duration_s", 0),
            "aggregate": aggregate,
            "summary": summary,
            "alerts": alerts,
            "failed_count": len(failed_alerts),
            "rps_img": f"data:image/png;base64,{rps_img}" if rps_img else None,
            "latency_img": f"data:image/png;base64,{latency_img}" if latency_img else None,
        }

        return template.render(**context)

    def save(self, html: str, filename: str = "report.html") -> str:
        """Save HTML report and return absolute path."""
        output_path = self.output_dir / filename
        output_path.write_text(html, encoding="utf-8")
        return str(output_path.resolve())
