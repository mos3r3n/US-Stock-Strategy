# Training and research: `trainer`

`trainer` is a research-only training framework. It takes a policy file as the starting point, simulates candidate parameters on the time windows, score, constraints and search space written in a YAML config, picks the best and writes result tables and a candidate policy file. It **never modifies** `policy.json` or `policy_v4.json`, and the daily flow (`run.sh`) does not depend on it.

Config files and code are written in English, with comments in the configs explaining every option.

## 1. One training run, end to end

```
configs/experiments/xxx.yaml
        │  extends: ../base.yaml (merged level by level)
        ▼
 trainer.config  read and merge the config ── trainer.schema  check parameter names and values (a typo stops the run with a suggestion)
        │
        ▼
 starting policy = base_policy file + defaults (fill missing fields) + overrides (rewrite)
        │
        ▼
 trainer.cli  resolve cutoff / latest in the windows to dates (every candidate uses the same dates)
        │
        ▼
 trainer.search  generate candidates: grid (all combinations) or coordinate (step by step, each step on top of the previous best)
        │          each candidate's derived parameters are recomputed first (e.g. weekly_k = 4 x per_cat)
        ▼
 trainer.evaluate  for each candidate and window, run portfolio.simulate (day by day) and compute metrics
        │          cached per (parameters, window); parallel with --workers N
        ▼
 trainer.objective  take `metric` on the role: score windows, combine with `aggregate`, subtract `penalty`, check `constraints`
        │
        ▼
 trainer.output  write selection.csv, compare.csv, summary.md, policy_<name>.json, config.resolved.yaml, log.txt
```

## 2. Commands

```bash
python3 -m pip install --user -r requirements.txt                          # pandas, numpy, pyyaml
python3 -m trainer params                                                  # every policy parameter, its meaning, v3 / v4 values
python3 -m trainer show configs/experiments/v4_cap_grid.yaml               # print the merged config and check it, no run
python3 -m trainer eval configs/experiments/compare_current.yaml           # compare the `compare` policies only (about 1 minute)
python3 -m trainer run  configs/experiments/v4_cap_grid.yaml --workers 4   # search (24 candidates, about 1 minute)
```

- `--workers N`: parallel processes. 0 = CPU cores − 1; 4–6 on an M-series MacBook Air.
- `--out DIR`: output folder (default: `output_dir` in the config).
- `params --policy a.json b.json`: show the values in any policy files.

## 3. Time windows: which data chooses the parameters

| Window | Range | Role | Use |
|---|---|---|---|
| `train_2015_18` | 2015-01 to 2018-12 | `score` | scoring |
| `train_2019_22` | 2019-01 to 2022-12 | `score` | scoring |
| `train_2023_25` | 2023-01 to 2025-10-24 (freeze date) | `score` | scoring |
| `train_full` | 2015-01 to 2025-10-24 | `report` | shown in tables only |
| `reference` | 2025-10-27 to latest | `reference` | shown in tables only, never used to select |

- **Why three segments**: each starts again from USD 90,000 and the score is the average (or the worst) of the three. A parameter set must cope with bull, bear and sideways markets rather than ride one big run.
- **Why not select on `reference`**: it is data after the freeze. Choosing parameters after looking at it means it is no longer an out-of-sample test.
- Every window is an independent simulation that starts with no positions.

## 4. Score, constraints and penalties

```yaml
objective:
  metric: sharpe_rf        # Sharpe of returns in excess of 13-week T-bills (recommended)
  aggregate: mean          # mean | min | median across the scoring windows
  constraints:             # optional: reject a candidate if any scoring window breaks a limit
    maxdd: {min: -0.22}    #   max drawdown no deeper than -22%
    max_single: {max: 0.20}
  penalty: {vol: 0.5}      # optional: score -= 0.5 x mean annual volatility
```

| Metric | Meaning |
|---|---|
| `sharpe_rf` | annualised Sharpe in excess of 13-week T-bills (recommended) |
| `sharpe` | Sharpe without the risk-free deduction (early definition; use it to reproduce old results) |
| `sortino`, `calmar` | Sharpe on downside volatility only; CAGR / max drawdown |
| `cagr`, `total`, `vol`, `maxdd` | annual return, total return, annual volatility, max drawdown |
| `alpha_qqq`, `beta_qqq` (and `_spy`) | regression on QQQ (or SPY): beta and annualised alpha |
| `max_single` | highest share of equity in one stock during the period |
| `share_stocks`, `util`, `trades` | share of P&L from stock trades, average invested share, number of trades |

- `aggregate: min` is more conservative: a parameter set scores as well as its worst segment.
- A candidate that breaks a constraint scores −∞; the reason is in the `rejected` column of `selection.csv`.
- Unknown metric names are rejected by the config check.

## 5. Search methods

**Grid (`mode: grid`)**: evaluate the cartesian product of every parameter's values. Good for 2–3 parameters with a few values each.

```yaml
search:
  mode: grid
  grid:
    cap_single: [null, 0.15, 0.10]              # null = no cap
    per_cat: [1, 2]
    entry_a: {from: 0.3, to: 0.7, step: 0.1}    # a range, both ends included
```

**Coordinate (`mode: coordinate`)**: tune one group of parameters per step, in order; each step tries all its options on top of the best result so far and keeps the highest score (ties go to the option written first). Good when there are many parameters and a full grid is too slow, but every step picks "the best", so training results come out optimistic.

```yaml
search:
  mode: coordinate
  steps:
    - {name: sizing, grid: {slot_mult: [2, 3], spy_frac: [0.5, 1.0]}}
    - {name: tech exits, param: exit_by_cat.2.tp_fixed, values: [0.06, 0.08, 0.10]}
    - name: pause rule
      options:                                  # listed alternatives, each may change several parameters
        - {label: track52, set: {exclude_rule: track52}}
        - {label: none, set: {exclude_rule: none}}
```

**Derived parameters** (`search.derive`) are recomputed after a candidate's parameters are set; expressions may only use parameter names, numbers, `+ - * / // ( )` and `min`, `max`, `round`. `base.yaml` sets `weekly_k: 4 * per_cat` and `monthly_max: 15 * per_cat`, so changing `per_cat` alone also moves the weekly and monthly limits.

**Parameter checks**: every parameter name and value written in `search`, `overrides`, `defaults` and `compare.set` is checked against the table below. A wrong name (e.g. `slot_multi`) stops the run with "did you mean `slot_mult`"; a wrong value for a parameter with fixed choices (e.g. `regime`) is also an error. Searching a "pipeline output" or "record only" field prints a note.

## 6. Parameter reference

Generated from `trainer/schema.py`; the v3 / v4 columns are the current values in the policy files ("—" = the field is absent and its default applies).

- **tunable**: fine to put in a search.
- **research switch**: options tried in experiments, unused by v3 and v4.
- **pipeline output**: produced by the classification, range-model or point-in-time pipeline; do not edit it in trainer.
- **record only**: descriptive; the simulation does not read it.

`<c>` in a path is a category number: 1 healthcare, 2 big tech, 3 semis & AI hardware, 4 defensive & consumer, 5 cyclical. For example `exit_by_cat.2.tp_fixed` is big tech's take profit.

```{include} ../_generated/params.md
```

## 7. Experiment config fields

| Field | Meaning |
|---|---|
| `extends` | config(s) to inherit (relative path, can be a list, any depth); dicts merge key by key, lists are replaced |
| `name`, `title`, `description` | name (also part of output file names), title, description |
| `base_policy` | starting policy file |
| `defaults` | values filled in when the policy file lacks the field |
| `overrides` | parameters rewritten on the starting policy (not searched) |
| `settings` | `capital`, `workers`, `max_single_step` (how often the single-stock share is checked), `report_all_windows` (run every candidate on every window) |
| `windows` | time windows and roles (section 3) |
| `objective` | score (section 4) |
| `search` | `mode`, `grid` or `steps`, `derive` (section 5) |
| `compare` | policies listed next to the result: `id`, `label`, `policy`, optional `set` to change parameters on that policy |
| `output_dir` | output folder |
| `result_label`, `result_policy` | name of this run's result in the compare table; `name` / `version` / `note` of the written policy file |
| `docs` | `true` / `false`: show under "Research → New experiments" |

## 8. Output files

| File | Contents |
|---|---|
| `selection.csv` | every candidate's score, reject reason and metrics per window (columns `metric|window`) |
| `compare.csv` | the `compare` policies (plus this run's result) on every window |
| `summary.md` | readable summary: chosen parameters, Sharpe / CAGR / drawdown / single-stock share per window |
| `policy_<name>.json` | the policy chosen by this run (`run` only); research only, never read by the daily flow |
| `config.resolved.yaml` | the full config actually used (merged, dates resolved) |
| `log.txt` | run log |

## 9. Existing experiments

| Config | Mode | Description | Output |
|---|---|---|---|
| `compare_current.yaml` | eval | v3 and v4 on 5 windows; also the list of lines in the return chart | `research/compare_current/` |
| `v4_cap_grid.yaml` | grid | single-stock cap x names per category x order size, 24 combinations (source of v4's sizing) | `research/runs/v4_cap_grid/` |
| `pit_compare.yaml` | eval | fixed vs point-in-time representatives (selection bias) | `research/runs/pit_compare/` |
| `pit_cap_grid.yaml` | grid | the same grid on point-in-time v3 (robustness check) | `research/runs/pit_cap_grid/` |

`v4_cap_grid` matches the original script `research/2026-12-03_v4_cap/cap_test.py` exactly and serves as a regression test of the framework. Checks beyond training (walk-forward, overfitting probability, delisting scenarios, factor attribution) are in `research/2026-12-03_validation/validate.py`; see [Research](../results/research.md).

## 10. Add a new experiment and show it on the site

1. Create `configs/experiments/exp_<name>.yaml` (the name must start with `exp_`) with `extends: ../base.yaml`, `name`, `title`, `description`, `base_policy` (usually `policy_v4.json`), `output_dir: research/runs/exp_<name>` and `search`. Make the first option the current setting; the "vs. first row" column compares against it. Keep `settings: {report_all_windows: true}` so the tables get the full-training and reference columns.
2. Check it: `python3 -m trainer show configs/experiments/exp_<name>.yaml`.
3. Run it: `python3 -m trainer run configs/experiments/exp_<name>.yaml --workers 4`. To test the same change on v3, create `exp_<name>_v3.yaml` with only `extends`, `name`, `base_policy: policy.json` and `output_dir`.
4. Rebuild the docs (double-click `Docs.command`); the results appear under "Research → New experiments". Write the conclusion in `docs/results/research.md` (and `docs/en/results/research.md`). If the change is rejected, delete its config and results and add a line to the "Dropped variants" table.

## 11. From research to use

1. Select only on `score` windows; `reference` is looked at, never used to select.
2. Write the chosen parameters to a new file (e.g. `policy_v5.json`); never overwrite `policy.json`.
3. Run it in parallel as a forward test first: `python3 report.py policy_v5.json dash/v5` gives the full report; add it to the comparison list in `v4.py` and record the forward start date.
4. Check it with the methods in `research/2026-12-03_validation/validate.py`: walk-forward, overfitting probability, Deflated Sharpe against the 70/30 mix.
5. Only after a long enough forward record (at least a year and over a hundred trades is a good rule) that still beats the 70/30 mix, consider switching, and note it in the [Changelog](../reference/changelog.md).

## 12. Beware of overfitting

- The more parameters and the finer the values you search, the better training looks and the more the forward test disappoints. Coordinate search picks the best at every step, which makes this worse.
- A chosen value at the edge of the search range (e.g. order size x4) means the result is still drifting to an extreme.
- Large score jumps between neighbouring values mean noise.
- When the parameter surface is flat (many sets score about the same), picking "the best" is meaningless; choose the simplest, most diversified one.
- Prefer changes that leave training almost unchanged while clearly lowering risk (e.g. a single-stock cap) over changes that improve training a lot.
- If "pipeline output" items such as representatives or categories use hindsight, even careful training will be optimistic; fix those first (see "Selection bias"), then tune.
