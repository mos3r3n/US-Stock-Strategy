# 美股周度回调策略

用美股百强里 21 只代表股做“每周回调限价买入、固定止盈止损、最长持有一季”的规则化策略，配合 30% QQQ 长期仓。参数只用 2015-01 至 2025-10-24 的数据选出并冻结，之后只喂新行情，用 9 万美元模拟盘检验。

源代码：[github.com/mos3r3n/US-Stock-Strategy](https://github.com/mos3r3n/US-Stock-Strategy)

```{admonition} 提示
:class: warning
仅供研究参考，不构成投资建议。回测用今天的百强名单回溯，有幸存者偏差。
```

## 当前结论

- **v3**（`policy.json`）是唯一在用的冻结策略，2025-10-27 起的模拟盘是真正的样本外记录。
- **v4**（`policy_v4.json`）是并行候选：代表股每年按当时市值重选，单只 ≤10%、每类每周 2 只。它去掉了 v3 的事后选股偏差，但最近的领先主要来自名单与行情的组合，见 [v3 与 v4 对比分析](results/v3-vs-v4.md)。
- v3 冻结后的成绩主要来自一次重仓微软，模拟假设稍有变化就会大幅下降；v4 在不同假设下稳定得多，见 [研究过程 → 成交与价格口径](results/research.md)。
- 两者相对“70% QQQ + 30% 国库券”的优势在统计上都不显著，见 [研究过程 → 验证](results/research.md)。v4 的前向记录从 2026-12-04 收盘起算。

## 最新状态

用上方“查看策略”按钮在 v3（在用）和 v4（候选）之间切换，本页卡片和“下单与持仓”“交易记录”“表现”页都会跟着变。

```{include} _generated/kpis.md
```

```{include} _generated/market.md
```

## 收益曲线

选择时间段和策略；“回撤”显示从区间内高点算起的跌幅。下方表格按所选区间重新计算。虚线标出冻结日（2025-10-24）和 v4 前向起点。

```{raw} html
<div class="ts-chart" data-default="v3,v4,B70,SPY"></div>
```

## v4 前向对照

v4（每年按时点市值重选代表股；单股 ≤10%、每类每周 2 只、额度 ×3）与 v3 并行运行，v3 仍是唯一在用的策略。差异见 [v4 候选](strategy/candidates.md)。

```{include} _generated/v4.md
```

## 风险提示

```{include} _generated/alerts.md
```

## 从这里开始

```{raw} html
<div class="navcards">
<a href="https://github.com/mos3r3n/US-Stock-Strategy"><b>GitHub 仓库</b><span>全部代码、策略参数、研究记录和本文档的源文件</span></a>
<a href="summaries/daily.html"><b>每日小结</b><span>每个交易日的风险提示、大盘、模拟盘、成交与待挂单</span></a>
<a href="summaries/weekly.html"><b>周小结</b><span>本周涨跌、每日走势、成交与提示、下周日程</span></a>
<a href="daily/orders.html"><b>下单与持仓</b><span>下周推荐买单、模拟盘持仓、全部代表股状态</span></a>
<a href="daily/trades.html"><b>交易记录</b><span>模拟盘每一笔成交、胜率与盈亏比</span></a>
<a href="daily/macro.html"><b>宏观与成交量</b><span>数据发布日程、利率通胀就业、量比</span></a>
<a href="strategy/rules.html"><b>策略规则</b><span>股票池、每周选股、限价买入、止盈止损、仓位</span></a>
<a href="results/performance.html"><b>表现</b><span>任选区间与策略的收益曲线，策略与基准</span></a>
<a href="results/v3-vs-v4.html"><b>v3 与 v4 对比分析</b><span>差别来自哪里、能否持续</span></a>
<a href="results/research.html"><b>研究过程</b><span>单股上限网格、选择偏差、已放弃的方案</span></a>
<a href="guide/quickstart.html"><b>快速开始</b><span>安装、看结果、更新行情、跑研究</span></a>
<a href="guide/pipeline.html"><b>数据与运行流程</b><span>每日流程、定时任务、仪表板、风险提示</span></a>
<a href="guide/training.html"><b>训练与研究</b><span>流程、参数说明、YAML 配置</span></a>
<a href="guide/code.html"><b>代码导览</b><span>每个文件的作用与一次决策的代码路径</span></a>
</div>
```

```{toctree}
:caption: 每日
:hidden:

daily/orders
daily/trades
daily/macro
```

```{toctree}
:caption: 小结
:hidden:

summaries/daily
summaries/weekly
```

```{toctree}
:caption: 策略
:hidden:

strategy/rules
strategy/candidates
```

```{toctree}
:caption: 结果
:hidden:

results/performance
results/v3-vs-v4
results/research
```

```{toctree}
:caption: 使用指南
:hidden:

guide/quickstart
guide/pipeline
guide/training
guide/code
```

```{toctree}
:caption: 参考
:hidden:

reference/glossary
reference/research-log
reference/changelog
reference/api
```
