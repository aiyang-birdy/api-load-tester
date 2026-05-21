# 压测目标
BASE_URL = "https://jsonplaceholder.typicode.com"

# 压测参数（可被 CLI 覆盖）
DEFAULT_USERS = 10          # 并发用户数
DEFAULT_SPAWN_RATE = 2      # 每秒新增用户数
DEFAULT_DURATION = "30s"    # 持续时间
DEFAULT_HOST = BASE_URL

# 阈值配置
THRESHOLD = {
    "p99_latency_ms": 2000,    # P99 延迟不超过 2000ms
    "p90_latency_ms": 1000,    # P90 延迟不超过 1000ms
    "error_rate_pct": 1.0,     # 错误率不超过 1%
    "min_rps": 5.0,            # 最低 RPS
}
