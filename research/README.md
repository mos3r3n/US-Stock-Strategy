# 研究目录

| 目录 | 内容 | 怎么重跑 |
|---|---|---|
| `2026-10-28_v3/` | v3 重新训练（`v3_study.py`）与入金计划回测 | 见该目录 README |
| `2026-12-03_v4_cap/` | 单股上限研究原始脚本与结果 | `python3 research/2026-12-03_v4_cap/cap_test.py`，或 `python3 -m trainer run configs/experiments/v4_cap_grid.yaml` |
| `2026-12-03_v4_retrain/` | 全面重新训练原始脚本、`policy_v4r.json` | `python3 research/2026-12-03_v4_retrain/retrain.py`，或 `python3 -m trainer run configs/experiments/v4_retrain.yaml` |
| `runs/` | `trainer` 按 `configs/experiments/*.yaml` 生成的结果，每个子目录有 `summary.md`、`selection.csv`、`compare.csv`、`config.resolved.yaml`、`log.txt` | 见 `docs/TRAINING.md` |
| `compare_current/` | v3 / v4A / v4C / v4R 五窗口对照 | `python3 -m trainer eval configs/experiments/compare_current.yaml` |

新研究请写成 `configs/experiments/` 下的 YAML，结果放在 `research/runs/<name>/`。

仅供研究参考，不构成投资建议。
