# 美股百强 · 五类十五股周度策略

报告页面（Claude 仪表板）：https://claude.ai/artifact/81zFaje8gUwnx6W4TB5mq1

## 时间划分（防止信息泄漏）
- 数据：雅虎财经日线，2020-07-01 起（前半年只用于计算波动率）
- 训练/滚动验证期：2021-01-01 ~ 2026-04-22（冻结日 CUTOFF）
- 封存验证期：2026-04-23 起（近6个月），其中 2026-07-23 起为近3个月
- 所有参数（分类、代表股、波动率估计、分位数表、买卖规则、概率）只用冻结日前的数据定出，保存在 params.json，之后不再改动

## 文件
| 文件 | 作用 |
|---|---|
| config.py | 日期切分和周期定义 |
| load.py | 读取 data/us_prices.json.gz，生成复权 OHLC |
| universe.py | 按冻结日估算市值取前100 |
| engine.py | 波动率特征、未来最高/最低价、面板数据 |
| select_model.py | 三折滚动验证，比较波动率估计和分组方式 |
| reps.py | 聚类后每类选3只代表股 |
| trade.py / select_trade.py | 买入/止盈/止损网格回测与滚动选参 |
| freeze.py | 冻结所有参数，生成 params.json |
| holdout.py | 在封存期检验（覆盖率、交易结果） |
| live.py | 用冻结参数做区间预测、买卖计划和信号跟踪 |
| report_data.py / export_dash.py | 生成每周报告数据和仪表板数据文件（dash/*.json） |
| fetch_recent.js | 在内置浏览器里从雅虎拉最近几天的行情 |
| merge.py | 把增量行情并入 data/us_prices.json.gz |
| portfolio.py | 9万美元组合模拟与回测 |
| cap_test.py | 持仓上限回测 |
| excl_study.py / select_study.py / port_final.py | 剔除规则、每周选股排序、最终组合检验 |
| improve_study.py | 额度倍数/闲置资金买SPY/弱市减半 网格检验 |
| exit_study.py / trade_stats.py | 止盈止损方式对比、每笔交易统计（trade_stats.json） |
| cn_names.json | 股票中文名 |
| weekly.sh | 每周更新：merge → report_data → export_dash |

## 复现完整研究
python3 -c "..." 见各脚本；依赖 pandas、numpy、scipy。顺序：
reps 之前需先生成 panel.pkl（engine.build_panel，见对话中的步骤）→ select_model.py → reps.py → trade.py → select_trade.py 63 → freeze.py → holdout.py

## 规则摘要（冻结）
- 波动率 σ = (EWMA λ=0.94 + 63日 + 252日)/3（日波动率）
- 区间：P0·exp(±σ√N·q)，q 为训练期标准化极值的分位数（全体股票共用）
- 买入：周五收盘价 × exp(−0.5·σ√5)，限价，下周5个交易日有效
- 止盈止损：固定比例，止盈 +15%、止损 −10%（exit_study.py 对比了波动率法、3组固定比例和止损封顶；早期版本为 +1σ/−2σ 季度波动率）
- 最长持有63个交易日后按收盘价卖出；同日同时触发止盈止损按止损计；往返成本0.1%
- 每只股票同时最多3笔持仓（含当周挂单），满了跳过当周信号（cap_test.py 为回测）
- 每周最多推荐4只、每月最多15只：候选按本周跌幅/波动率排序（跌得最多先买），同类每周最多1只（select_study.py）
- 过去52周已平仓策略交易平均亏损（≥3笔）的股票暂停下新单（excl_study.py）
- 闲置现金按13周美国国库券收益率（^IRX）逐日计息，近似美元定存利率；2026-10-23前为月均值
- 每笔额度×1.5；标普500跌破200日线时新单减半；闲置资金扣除下周所需后一半买入SPY（improve_study.py，只用训练期选定）
- 个人偏好：防御类与利率敏感类（PG/JNJ/MCD/HD/UNP/DHR）不交易，30%资金长期持有SPY；大型科技类（MSFT/GOOGL/AMZN）占30%，半导体类、经济周期类各20%（params.json 的 cat_weight / spy_sleeve；pref_test.py 对比）
- 下次财报日期仅作提醒（data/earnings.json，每周随行情更新）
- 资金上限9万美元：五类各1/5，类内按波动率倒数加权，每只股票额度分3份，股数向下取整（portfolio.py；模拟组合从2026-04-23起）

## v2 试行版本（2026-10-27，与现行版本并行）
- v2_study.py：只用冻结日及以前的数据，剔除 SNDK、WDC、MU、AVGO；大型科技类代表股增到 6 只（同一打分与分散规则）；科技类止盈止损在训练期网格（止盈 6/8/10/12%，止损 4~8%）按组合夏普比率选出，结果 +6% / −4%，其余规则不变。参数在 params_v2.json，网格在 v2_study.csv，版本对比在 v2_compare.csv、v2_decomp.csv
- v2_report.py：每周生成 v2 的模拟组合与下周推荐（dash/v2_*.json）
- 训练期 v2 的夏普比率（1.02）低于现行版本（1.17），最大回撤较小；封存期结果只作参考
- real_account.py：按持仓表（data/holdings.csv）和 data/account.json 的现金生成“真实账户”一节

## 2015–2025 重新训练（2026-10-27，v1b / v2b）
- 数据：data/us_prices.json.gz 已向前补到 2014-01-02（retrain_2015/merge_hist.py 拼接，复权价在接缝处对齐）
- 切分：训练期 2015-01-01 至 2025-10-24，2025-10-27 起一年封存（retrain_2015/config.py）
- 流程：retrain_2015/prep.py（百强名单、五类聚类、面板）→ stage_a.py（波动率模型、代表股、买入/止盈止损网格）→ stage_b.py（组合规则逐项比较、v2b），参数在 params_v1b.json、params_v2b.json，对比在 retrain_compare.csv，逐项比较在 retrain_selection.csv
- 选择标准：三个训练分段（2015–18、2019–22、2023–25.10）夏普比率平均值最高；用户偏好（类别权重、30% SPY、9万上限、每周4只、每月15只）不变
- 候选里包含“涨后止损上移到成本”和“跟踪止损不设止盈”，训练期均未胜过固定 +10%/−8%
- 用今天的百强名单回溯，存在幸存者偏差

仅供研究参考，不构成投资建议。
