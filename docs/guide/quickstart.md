# 快速开始

## 安装

```bash
cd ~/AI-Learning/us_strategy
python3 -m pip install --user -r requirements.txt        # 运行与训练：pandas、numpy、pyyaml
python3 -m pip install --user -r docs/requirements.txt   # 构建文档：sphinx、myst-parser、furo、matplotlib
```

## 日常

| 想做什么 | 怎么做 |
|---|---|
| 看最新结果 | 双击 `Docs.command`：用 `dash/` 里的最新数据重建本文档站（简体、繁體和英文三套）并打开（首次会自动安装依赖）。右上角可以切换语言 |
| 让文档每天自动更新 | 运行一次 `bash tools/docs_autobuild.sh install`：每日数据写回后自动重建，浏览器里刷新即可（卸载：`uninstall`，查看：`status`） |
| 手动更新行情 | `python3 tools/fill_fetch.py 7 > /tmp/fetch.js`，在浏览器打开 `https://query1.finance.yahoo.com/v8/finance/chart/SPY`，开发者控制台粘贴运行；然后 `bash run.sh ~/Downloads/us_prices_update.json.gz` |
| 保存一个版本 | `git add -A && git commit -m "update $(date +%F)" && git push` |

平时不需要手动更新：每日风险检查（周二至周五）和周一周报两个 Claude 定时任务会取行情、运行 `run.sh`、更新 Claude 仪表板，并把数据写回项目文件夹。见 [数据与运行流程](pipeline.md)。

## 研究

```bash
python3 -m trainer params                                                  # 全部策略参数、含义和当前值
python3 -m trainer eval configs/experiments/compare_current.yaml          # 对照各方案（约 1 分钟）
python3 -m trainer run  configs/experiments/v4_cap_grid.yaml --workers 4  # 网格搜索（约 1 分钟）
```

测试：`python3 -m unittest discover tests`（约 2 秒），检查数据接口、模拟开关和配置检查。

新实验：复制 `configs/experiments/` 里的一个 YAML，改搜索空间或约束后运行。见 [训练框架](training.md)。

## 项目结构

```
policy.json  policy_v4.json  pit.py            策略参数（v3 冻结；v4 并行候选）与时点选股规则
usstrat/                                          核心代码包：数据、信号、成交、规则、组合模拟、指标、每日任务
report.py v4.py daily_check.py context.py merge.py run.sh   每日流程入口（调用 usstrat；也可用 python3 -m usstrat ...）
tests/                                            单元测试
trainer/  configs/                                训练框架与实验配置
tools/                                            取行情脚本、文档构建
data/  dash/                                      行情与仪表板数据
docs/  docs/en/                                   本文档站（简体 / 英文；繁體构建时自动生成）
research/  archive/                               研究结果与旧版本
```
