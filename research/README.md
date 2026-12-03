# 研究目录

| 目录 | 内容 | 怎么重跑 |
|---|---|---|
| `2026-10-28_v3/` | v3 重新训练（`v3_study.py`）与入金计划回测 | 见该目录 README |
| `2026-12-03_v4_cap/` | 单股上限研究原始脚本与结果 | `python3 research/2026-12-03_v4_cap/cap_test.py`，或 `python3 -m trainer run configs/experiments/v4_cap_grid.yaml` |
| `2026-12-03_v4_retrain/` | 全面重新训练原始脚本、`policy_v4r.json` | `python3 research/2026-12-03_v4_retrain/retrain.py`，或 `python3 -m trainer run configs/experiments/v4_retrain.yaml` |
| `2026-12-03_audit/` | 回应外部评估的核查：扣无风险夏普、β/α、混合基准、收益来源拆分、成本敏感性 | `python3 research/2026-12-03_audit/audit.py` |
| `runs/` | `trainer` 按 `configs/experiments/*.yaml` 生成的结果，每个子目录有 `summary.md`、`selection.csv`、`compare.csv`、`config.resolved.yaml`、`log.txt` | 见 `docs/TRAINING.md` |
| `compare_current/` | v3 / v4A / v4C / v4R 五窗口对照 | `python3 -m trainer eval configs/experiments/compare_current.yaml` |

`runs/exp_*` 是 2026-12-03 的三项重测（大盘过滤、移动止盈、波动率止损）及稳健性检查，解读见文档“研究过程”页。

新研究请写成 `configs/experiments/` 下的 YAML，结果放在 `research/runs/<name>/`。

仅供研究参考，不构成投资建议。
