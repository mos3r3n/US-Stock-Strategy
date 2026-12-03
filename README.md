# 美股周度回调策略（US-Stock-Strategy）

用美股百强里 21 只代表股做“每周回调限价买入、固定止盈止损、最长持有一季”的规则化策略，配合 30% QQQ 长期仓。所有参数只用 2015-01 至 2025-10-24 的数据选出并冻结，之后只喂新行情，用 9 万美元模拟盘检验。

> 仅供研究参考，不构成投资建议。回测用今天的百强名单回溯，有幸存者偏差。

仪表板：Claude 私有页面 https://claude.ai/artifact/81zFaje8gUwnx6W4TB5mq1 ；也可以在 Mac 上离线打开（双击 `Dashboard.command`，见下）。

## 当前状态（2026-12-03）

| 版本 | 文件 | 角色 | 说明 |
|---|---|---|---|
| **v3-QQQ** | `policy.json` | **唯一在用的冻结策略** | 2025-10-27 起模拟盘 +14.2%，最大回撤 −8.7%（截至 2026-12-02） |
| v4A | `policy_v4a.json` | 并行对照 | v3 + 单只股票 ≤ 净值 15% |
| v4C | `policy_v4c.json` | 并行对照 | 单只股票 ≤ 10%、每类每周最多 2 只、单笔额度 ×3 |
| v4R | `research/2026-12-03_v4_retrain/policy_v4r.json` | 研究，不运行 | 全面重新训练；训练期夏普更高但回撤更深，不建议使用 |

v4A、v4C 的前向成绩从 **2026-12-04 收盘** 起算，之前的部分挑选时已看过，只作参考。详见 [docs/results/performance.md](docs/results/performance.md)。

## 快速开始

```bash
cd ~/AI-Learning/us_strategy
python3 -m pip install --user -r requirements.txt      # pandas、numpy（scipy 只有存档脚本用）

# 1. 取最近几天行情：生成浏览器脚本，在雅虎财经页面的开发者控制台运行，会下载 us_prices_update.json.gz
python3 tools/fill_fetch.py 7 > /tmp/fetch.js
#    浏览器打开 https://query1.finance.yahoo.com/v8/finance/chart/SPY ，控制台粘贴 /tmp/fetch.js 运行

# 2. 一次跑完：并入行情 → v3 报告 → v4 对照 → 风险检查 → 成交量与宏观
bash run.sh ~/Downloads/us_prices_update.json.gz

# 3. 复现研究（各约 6–10 分钟，MacBook Air 可以跑）
python3 research/2026-12-03_v4_cap/cap_test.py
python3 research/2026-12-03_v4_retrain/retrain.py
```

### 在 Mac 上看仪表板（不需要 Claude、不联网）

在访达里双击项目文件夹中的 `Dashboard.command`，或在终端运行：

```bash
python3 tools/build_dashboard.py --open        # 生成 dashboard.html 并用浏览器打开
python3 tools/build_dashboard.py --serve 8765  # 或：本地服务，刷新页面即读最新数据
```

和 Claude 仪表板是同一份页面代码（`dash/index.html`），数据来自项目里的 `dash/*.json`，只用 Python 标准库。每日检查把新数据写回后，重新双击一次即可看到最新结果。

平时由两个 Claude 定时任务自动完成上面 1–2 步并更新仪表板：每日风险检查（周二至周五）和周一周报。见 [docs/guide/pipeline.md](docs/guide/pipeline.md)。

## 目录

```
policy.json            v3 冻结参数（唯一在用）
policy_v4a.json        v4A 候选（并行对照）
policy_v4c.json        v4C 候选（并行对照）
config.py load.py engine.py live.py portfolio.py   核心：读数据、波动率、买卖规则、组合模拟
report.py              v3 报告 → dash/meta|market|picks|portfolio|trades|equity|stats.json
v4.py                  v3/A/C 并行对照 → dash/v4_*.json
daily_check.py         风险提示 → dash/alerts.json
context.py             成交量与宏观（只作参考）→ dash/volume*|macro*.json，并追加提示
merge.py               把行情增量并入 data/us_prices.json.gz
fetch_recent.js        浏览器里拉雅虎日线（由定时任务或 tools/fill_fetch.py 填参数）
fetch_macro.js         浏览器里取 FRED 宏观数据与 FOMC 日程（周一周报用）
run.sh                 一次跑完全部步骤
tools/fill_fetch.py    生成可直接粘贴到浏览器控制台的 fetch 脚本
tools/build_dashboard.py  生成本地离线仪表板 dashboard.html（Dashboard.command 双击即用）
data/                  行情（2014-01 起）、财报日期、宏观数据缓存
dash/                  仪表板数据（JSON）和页面模板 index.html
docs/                  Sphinx 文档站：strategy/ results/ guide/ reference/；_ext/ 生成表格与曲线数据；用 tools/build_docs.py 构建
research/              研究记录（按日期）：v3 重训、v4 单股上限、v4 重新训练
archive/               旧版本（v1、v2、v2b）与 2015–2025 重训流程
```

## 文档

文档是一个 Sphinx 站点。首页显示最新状态卡片、可选时间段和策略的交互收益曲线、v4 前向对照和风险提示，每次构建都从项目数据重新生成：

```bash
python3 -m pip install --user -r docs/requirements.txt   # 第一次
python3 tools/build_docs.py --open                         # 生成 docs/_build/html 并打开
```

也可以在访达里双击 `Docs.command`（缺依赖会自动安装，然后构建并打开）。各页面的 Markdown 源文件在 GitHub 上也能直接读：

| 文档 | 内容 |
|---|---|
| [docs/strategy/rules.md](docs/strategy/rules.md) | 规则全文、参数与 `policy.json` 字段对照 |
| [docs/strategy/candidates.md](docs/strategy/candidates.md) | v4 候选与研究方案、参数对照、前向状态 |
| [docs/results/performance.md](docs/results/performance.md) | 交互收益曲线、v3 与基准、各方案五窗口对照与解读 |
| [docs/results/research.md](docs/results/research.md) | 单股上限网格、重新训练、防过拟合约定 |
| [docs/guide/quickstart.md](docs/guide/quickstart.md) | 安装、看结果、更新行情、跑研究 |
| [docs/guide/pipeline.md](docs/guide/pipeline.md) | 数据来源、每日/每周流程、脚本输入输出、仪表板、风险提示 |
| [docs/guide/training.md](docs/guide/training.md) | 训练框架 `python3 -m trainer` 与 YAML 配置 |
| [docs/reference/research-log.md](docs/reference/research-log.md) | 版本演变（v1 → v4）、方法约定、已知弱点 |
| [docs/reference/changelog.md](docs/reference/changelog.md) | 变更记录 |

表格中的数字（如 `docs/_generated/` 下的表、首页卡片和收益曲线）只有构建后的站点里才有。

## 隐私

真实账户资料（持仓、现金、挂单、券商导出）和读取它们的脚本已于 2026-12-03 删除。`.gitignore` 仍会挡住这些文件名，避免误传到 GitHub。

## 约定

1. `policy.json` 冻结，任何参数改动都作为新版本（新文件）并行检验，不覆盖旧版本。
2. 只用训练期（2015-01-02 至 2025-10-24）挑选参数，按三段训练子区间平均夏普评分；之后的数据只作检验。
3. 成交量和宏观数据只作展示与提醒，不进入任何买卖规则。
