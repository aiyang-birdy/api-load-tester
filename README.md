# API Load Tester

一个完整的 Python 性能测试工具，基于 Locust 压测引擎 + Pandas 数据分析 + Matplotlib 趋势图 + Jinja2 HTML 报告，适合面试展示。

## 技术栈

| 组件 | 用途 |
|------|------|
| **Locust** | 分布式压测执行引擎，支持 headless 模式输出 CSV |
| **Pandas** | CSV 结果数据解析、聚合统计 |
| **Matplotlib** | RPS 趋势图、延迟百分位趋势图 |
| **Jinja2** | HTML 报告模板渲染 |
| **Rich** | 终端输出美化（表格、颜色高亮、Panel） |
| **JSONPlaceholder** | 被测 API 系统（无需鉴权） |

## 架构设计

```
run_load_test.py (CLI 入口)
    │
    ├── ReportGenerator ──→ 调 Locust headless 执行压测
    │       │
    │       ├── locustfile.py ──→ 定义用户行为（4 个 Task，权重分配）
    │       │
    │       ├── stats_analyzer.py ──→ 读取 CSV，计算 P50/P90/P99/RPS/错误率
    │       │       ├── plot_rps_trend() ──→ 生成 RPS 趋势图（base64）
    │       │       └── plot_latency_trend() ──→ 生成延迟趋势图（base64）
    │       │
    │       ├── alert.py ──→ 阈值检查（P99≤2s, P90≤1s, 错误率≤1%, RPS≥5）
    │       │       └── print_summary() ──→ Rich 表格输出，超标红色高亮
    │       │
    │       └── template.html ──→ Jinja2 渲染 HTML 报告
    │
    └── settings.py ──→ 集中配置（阈值、用户数、持续时间）
```

### 设计亮点

1. **分层架构** — CLI 入口 → 报告生成 → 数据分析 → 阈值告警，职责清晰
2. **阈值告警** — 预设性能 SLA，自动检查并高亮超标指标
3. **趋势可视化** — 趋势图嵌入 HTML 报告，base64 内联无需额外文件
4. **可扩展** — 新增被测接口只需在 `locustfile.py` 加 `@task`，阈值在 `settings.py` 配置

## 项目结构

```
api-load-tester/
├── run_load_test.py          # CLI 入口（一键运行）
├── config/
│   ├── settings.py           # 压测参数 + 阈值配置
│   └── __init__.py
├── load_tests/
│   ├── locustfile.py         # Locust 用户行为（4 个 Task）
│   └── __init__.py
├── utils/
│   ├── stats_analyzer.py     # CSV 解析 + 统计计算 + 趋势图
│   ├── alert.py              # 阈值检查 + Rich 表格输出
│   └── __init__.py
├── reports/
│   ├── generator.py           # Locust 运行 + HTML 报告生成
│   ├── template.html          # Jinja2 HTML 报告模板
│   └── __init__.py
├── README.md
└── requirements.txt
```

## 快速开始

```bash
# 1. 安装依赖
pip install locust requests matplotlib pandas rich jinja2 -q

# 2. 运行压测（默认：10 用户，30s，JSONPlaceholder）
python run_load_test.py

# 3. 自定义参数
python run_load_test.py --users 20 --duration 60s
python run_load_test.py --host https://your-api.com --users 5 --spawn-rate 1

# 4. 查看报告
# 报告保存在 reports/output/report.html
```

## 输出效果

运行后将依次输出：

1. **启动 Banner** — Rich Panel 展示压测配置
2. **运行进度** — 显示 Locust 执行时间、请求数、RPS
3. **告警结果** — Rich 表格展示各阈值检查结果，超标红色高亮
4. **HTML 报告** — 完整的可视化报告，包含：
   - 汇总指标卡片（P50/P90/P99/RPS/错误率，颜色标注是否超阈值）
   - 告警区域（红色列出超标指标）
   - RPS 趋势图 + 延迟百分位趋势图
   - 各接口详细统计数据表格

## 扩展指南

- **新增被测接口**：在 `load_tests/locustfile.py` 添加新的 `@task` 方法
- **修改阈值**：在 `config/settings.py` 调整 `THRESHOLD` 字典
- **更换被测系统**：通过 `--host` 参数指定，或在 `settings.py` 修改 `BASE_URL`
- **自定义报告**：编辑 `reports/template.html` 的 Jinja2 模板

<!--
## 面试话术提示

Q: 这个工具的技术选型思路是什么？
A: 选择 Locust 是因为它原生支持分布式压测和 headless CSV 输出，方便自动化集成。Pandas 做数据分析是因为它能高效处理 CSV 并计算百分位。Matplotlib 生成趋势图嵌入 HTML，base64 内联避免了图片文件的依赖问题。Rich 提供了终端输出的人性化体验。

Q: 为什么采用分层架构？
A: 分层（CLI → 报告生成 → 数据分析 → 阈值告警）让每一层职责单一，方便维护和扩展。比如如果要替换 Locust 为 k6 或 wrk，只需要修改 ReportGenerator 的 run_locust 方法。

Q: 阈值告警的设计考虑了什么？
A: 阈值从配置文件中读取，不硬编码，方便不同被测系统的 SLA 调整。告警结果用 Rich 表格输出，超标项红色高亮，第一时间让测试人员发现问题。

Q: 趋势图为什么要 base64 内联？
A: HTML 报告一个文件，不需要额外图片文件，方便分享和归档。同时避免文件系统权限问题。
-->
