# 研究目录

| 目录 | 内容 | 怎么重跑 |
|---|---|---|
| `2026-10-28_v3/` | v3 重新训练（`v3_study.py`）与入金计划回测 | 见该目录 README |
| `2026-12-03_v4_cap/` | 单股上限研究原始脚本与结果（v4M 仓位参数的来源） | `python3 research/2026-12-03_v4_cap/cap_test.py`，或 `python3 -m trainer run configs/experiments/v4_cap_grid.yaml` |
| `2026-12-03_audit/` | 回应外部评估的核查：扣无风险夏普、β/α、混合基准、收益来源拆分、成本敏感性 | `python3 research/2026-12-03_audit/audit.py` |
| `2026-12-03_data_audit/` | 行情质量、原始价格重放、股票池与代表股的选择过程 | 见该目录 README |
| `2026-12-03_pit/` | 时点代表股：生成 `policy_v4m.json`、v3 的时点对照版和每年名单 | `python3 research/2026-12-03_pit/pit_universe.py` |
| `2026-12-03_validation/` | 验证层：walk-forward、PBO、Deflated Sharpe、退市情景、Carhart 归因 | `python3 research/2026-12-03_validation/validate.py all`（约 1 分钟） |
| `runs/` | `trainer` 按 `configs/experiments/*.yaml` 生成的结果：`v4_cap_grid`、`pit_compare`、`pit_cap_grid` | `python3 -m trainer run|eval configs/experiments/<名字>.yaml` |
| `compare_current/` | v3 / v4M 五窗口对照 | `python3 -m trainer eval configs/experiments/compare_current.yaml` |

已放弃的方案（v4A、v4C、v4R、v4L、规则 S、大盘过滤、移动止盈、波动率止损、每日策略）在 `archive/2026-12-03_rejected/`，原因见文档“研究过程 → 已放弃的方案”。

新研究请写成 `configs/experiments/` 下的 YAML，结果放在 `research/runs/<name>/`。

仅供研究参考，不构成投资建议。
