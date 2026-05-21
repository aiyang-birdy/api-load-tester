"""Analyze Locust CSV output and compute latency percentiles, RPS, error rates."""
import os
import base64
import io
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


class StatsAnalyzer:
    def __init__(self, csv_stats_path: str, csv_history_path: str):
        self.csv_stats_path = csv_stats_path
        self.csv_history_path = csv_history_path
        self.stats_df = None
        self.history_df = None
        self.loaded = False

    def load(self) -> bool:
        """Read locust_stats.csv and locust_stats_history.csv. Return True on success."""
        try:
            if not os.path.exists(self.csv_stats_path):
                return False
            self.stats_df = pd.read_csv(self.csv_stats_path)
            if os.path.exists(self.csv_history_path):
                self.history_df = pd.read_csv(self.csv_history_path)
            else:
                self.history_df = None
            self.loaded = True
            return True
        except Exception:
            return False

    def get_summary(self) -> dict:
        """Return per-endpoint stats: P50/P90/P99/avg/min/max/RPS/error_count/error_rate."""
        if not self.loaded or self.stats_df is None:
            return {}

        # Skip the Aggregated row
        df = self.stats_df[self.stats_df["Name"] != "Aggregated"].copy()
        df = df[df["Type"] != "Aggregated"]

        summary = {}
        for _, row in df.iterrows():
            name = row["Name"]
            summary[name] = {
                "p50_ms": round(row["50%"], 2) if pd.notna(row["50%"]) else 0,
                "p90_ms": round(row["90%"], 2) if pd.notna(row["90%"]) else 0,
                "p99_ms": round(row["99%"], 2) if pd.notna(row["99%"]) else 0,
                "avg_ms": round(row["Average Response Time"], 2) if pd.notna(row["Average Response Time"]) else 0,
                "min_ms": round(row["Min Response Time"], 2) if pd.notna(row["Min Response Time"]) else 0,
                "max_ms": round(row["Max Response Time"], 2) if pd.notna(row["Max Response Time"]) else 0,
                "rps": round(row["Requests/s"], 2) if pd.notna(row["Requests/s"]) else 0,
                "total_rps": round(row.get("Total Request/s", 0), 2) if pd.notna(row.get("Total Request/s", 0)) else 0,
                "error_count": int(row.get("Failures", 0) or 0),
                "error_rate_pct": round(row.get("Failure %", 0), 2) if pd.notna(row.get("Failure %", 0)) else 0,
                "request_count": int(row.get("Total Requests", 0) or 0),
                "failures": int(row.get("Failures", 0) or 0),
            }
        return summary

    def get_aggregate(self) -> dict:
        """Return the Aggregated row as a dict."""
        if not self.loaded or self.stats_df is None:
            return {}

        agg = self.stats_df[self.stats_df["Name"] == "Aggregated"]
        if agg.empty:
            # Try by Type column
            agg = self.stats_df[self.stats_df["Type"] == "Aggregated"]
        if agg.empty:
            return {}

        row = agg.iloc[0]
        return {
            "p50_ms": round(row["50%"], 2) if pd.notna(row["50%"]) else 0,
            "p90_ms": round(row["90%"], 2) if pd.notna(row["90%"]) else 0,
            "p99_ms": round(row["99%"], 2) if pd.notna(row["99%"]) else 0,
            "avg_ms": round(row["Average Response Time"], 2) if pd.notna(row["Average Response Time"]) else 0,
            "min_ms": round(row["Min Response Time"], 2) if pd.notna(row["Min Response Time"]) else 0,
            "max_ms": round(row["Max Response Time"], 2) if pd.notna(row["Max Response Time"]) else 0,
            "rps": round(row["Requests/s"], 2) if pd.notna(row["Requests/s"]) else 0,
            "total_rps": round(row.get("Total Request/s", 0), 2) if pd.notna(row.get("Total Request/s", 0)) else 0,
            "error_count": int(row.get("Failures", 0) or 0),
            "error_rate_pct": round(row.get("Failure %", 0), 2) if pd.notna(row.get("Failure %", 0)) else 0,
            "request_count": int(row.get("Total Requests", 0) or 0),
        }

    def plot_rps_trend(self, output_path: str) -> str:
        """Plot RPS over time from history CSV. Save as PNG, return base64."""
        if self.history_df is None or self.history_df.empty:
            return ""

        try:
            df = self.history_df.copy()
            # Locust v2 history CSV columns: Timestamp, Total Request/s, Total Requests, ...
            if "Timestamp" not in df.columns:
                return ""

            # Convert timestamp (epoch seconds) to datetime
            df["time"] = pd.to_datetime(df["Timestamp"], unit="s", errors="coerce")
            if df["time"].isna().all():
                df["time"] = pd.to_datetime(df["Timestamp"], errors="coerce")

            rps_col = "Total Request/s"
            if rps_col not in df.columns:
                rps_col = "Total Requests/s"
            if rps_col not in df.columns and "Requests/s" in df.columns:
                rps_col = "Requests/s"

            plt.figure(figsize=(10, 4))
            plt.plot(df["time"], df.get(rps_col, 0), color="#2196F3", linewidth=2, marker="o", markersize=3)
            plt.fill_between(df["time"], df.get(rps_col, 0), alpha=0.1, color="#2196F3")
            plt.title("RPS Trend Over Time", fontsize=14, fontweight="bold")
            plt.xlabel("Time")
            plt.ylabel("RPS")
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()

            buf = io.BytesIO()
            plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
            plt.close()
            buf.seek(0)
            return base64.b64encode(buf.read()).decode("utf-8")
        except Exception:
            return ""

    def plot_latency_trend(self, output_path: str) -> str:
        """Plot P50/P90/P99 latency over time. Return base64 PNG."""
        if self.history_df is None or self.history_df.empty:
            return ""

        try:
            df = self.history_df.copy()
            if "Timestamp" not in df.columns:
                return ""

            df["time"] = pd.to_datetime(df["Timestamp"], unit="s", errors="coerce")
            if df["time"].isna().all():
                df["time"] = pd.to_datetime(df["Timestamp"], errors="coerce")

            # History CSV has percentile columns like "50%", "90%", "99%"
            percentiles = ["50%", "90%", "99%"]
            colors = ["#4CAF50", "#FF9800", "#F44336"]
            labels = ["P50", "P90", "P99"]

            plt.figure(figsize=(10, 4))
            for pct, color, label in zip(percentiles, colors, labels):
                if pct in df.columns:
                    plt.plot(df["time"], df[pct], color=color, linewidth=2, label=label, marker="o", markersize=3)

            plt.legend()
            plt.title("Latency Percentiles Over Time", fontsize=14, fontweight="bold")
            plt.xlabel("Time")
            plt.ylabel("Latency (ms)")
            plt.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()

            buf = io.BytesIO()
            plt.savefig(buf, format="png", dpi=150, bbox_inches="tight")
            plt.close()
            buf.seek(0)
            return base64.b64encode(buf.read()).decode("utf-8")
        except Exception:
            return ""
