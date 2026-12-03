# Quick start

## Install

```bash
cd ~/AI-Learning/us_strategy
python3 -m pip install --user -r requirements.txt        # running and training: pandas, numpy, pyyaml
python3 -m pip install --user -r docs/requirements.txt   # building the docs: sphinx, myst-parser, furo, matplotlib
```

## Day to day

| What | How |
|---|---|
| See the latest results | Double-click `Docs.command`: rebuilds this site (Chinese and English) from the latest data in `dash/` and opens it (installs missing packages the first time). Switch language with the button at the top right |
| Rebuild the docs automatically every day | Run `bash tools/docs_autobuild.sh install` once: after each daily data write-back the site is rebuilt; just refresh the browser (`uninstall`, `status` also exist) |
| Update prices by hand | `python3 tools/fill_fetch.py 7 > /tmp/fetch.js`, open `https://query1.finance.yahoo.com/v8/finance/chart/SPY` in a browser, paste the script in the developer console; then `bash run.sh ~/Downloads/us_prices_update.json.gz` |
| Save a version | `git add -A && git commit -m "update $(date +%F)" && git push` |

You normally do not need to update anything by hand: two Claude scheduled tasks, the daily risk check (Tuesday to Friday) and the Monday weekly report, fetch prices, run `run.sh`, update the Claude dashboard and write the data back to the project folder. See [Data and pipeline](pipeline.md).

## Research

```bash
python3 -m trainer params                                                  # every policy parameter, its meaning and current values
python3 -m trainer eval configs/experiments/compare_current.yaml          # compare the policies (about 1 minute)
python3 -m trainer run  configs/experiments/v4_cap_grid.yaml --workers 4  # grid search (about 1 minute)
```

Tests: `python3 -m unittest discover tests` (about 2 seconds) check the data interface, the simulation switches and the config checks.

New experiment: write a YAML in `configs/experiments/` with a search space or constraints and run it. See [Training and research](training.md).

## Project layout

```
policy.json  policy_v4.json  pit.py            parameters (v3 frozen; v4 parallel candidate) and the point-in-time rule
usstrat/                                          core package: data, signals, execution, rules, portfolio simulation, metrics, daily jobs
report.py v4.py daily_check.py context.py merge.py run.sh   daily entry points (call usstrat; or python3 -m usstrat ...)
tests/                                            unit tests
trainer/  configs/                                training framework and experiment configs
tools/                                            price fetch helper, docs build
data/  dash/                                      prices and dashboard data
docs/  docs/en/                                   this site (Chinese / English)
research/  archive/                               research results and old versions
```

See the [Code guide](code.md) for what each file does.
