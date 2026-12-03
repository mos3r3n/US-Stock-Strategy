# 美股周度回调策略

用美股百强里 21 只代表股做“每周回调限价买入、固定止盈止损、最长持有一季”的规则化策略，配合 30% QQQ 长期仓。参数只用 2015-01 至 2025-10-24 的数据选出并冻结，之后只喂新行情，用 9 万美元模拟盘检验。

```{admonition} 提示
:class: warning
仅供研究参考，不构成投资建议。回测用今天的百强名单回溯，有幸存者偏差。
```

**[打开交互仪表板（离线版）](_static/dashboard.html)**：与 Claude 仪表板是同一份页面，数据来自项目里的 `dash/*.json`。

## 最新状态

```{include} _generated/status.md
```

## v3 回测与模拟盘

v3（`policy.json`）是唯一在用的冻结策略。虚线是冻结日（2025-10-24），左边是训练期，右边是封存期（样本外）。

![v3 与标普500累计收益](_static/gen/equity.svg)

```{include} _generated/v3_stats.md
```

## v4 候选（与 v3 并行）

- **A**：v3 + 单只股票不超过净值 15%。
- **C**：单只股票不超过 10%、每类每周最多 2 只、单笔额度 ×3。

三套都从 2025-10-27 起连续模拟。前向成绩从 2026-12-04 收盘起算，之前的部分挑选时已看过，只作参考。

![v3、A、C 与标普500累计收益（2025-10-27 起）](_static/gen/v4_curve.svg)

```{include} _generated/v4.md
```

## 研究方案对照

训练期三段（score）、训练全段（report）和参考期（reference，挑选时已看过）的结果。v4R 是不加约束的全面重新训练，v4L 是加了回撤与单股约束的重新训练，都只是研究，没有启用。解读见 [结果](RESULTS.md)。

```{include} _generated/compare.md
```

```{toctree}
:maxdepth: 2
:caption: 文档
:hidden:

STRATEGY
RESULTS
PIPELINE
TRAINING
RESEARCH_LOG
CHANGELOG
api
```

## 文档目录

| 页面 | 内容 |
|---|---|
| [策略规则](STRATEGY.md) | 规则全文、参数与 `policy.json` 字段对照、v4 各方案的差异 |
| [结果](RESULTS.md) | 训练期、封存期、单股上限网格和重新训练的全部结果与解读 |
| [数据与运行流程](PIPELINE.md) | 数据来源、每日/每周流程、脚本输入输出、仪表板、风险提示 |
| [训练框架](TRAINING.md) | `python3 -m trainer` 与 YAML 配置 |
| [研究记录](RESEARCH_LOG.md) | 版本演变、方法约定、已知弱点 |
| [变更记录](CHANGELOG.md) | 每次改动 |
| [代码参考](api.md) | 核心模块与训练框架的 API |

本页的表和图在每次构建文档时从项目数据重新生成（`docs/_ext/gen_results.py`）。
