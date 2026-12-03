"""时点代表股（2026-12-03，回应外部评估：point-in-time 股票池）。生成 v4M 策略文件和 v3 的时点对照版。
用法（项目根目录）：python3 research/2026-12-03_pit/pit_universe.py

规则 M（实现见根目录 pit.py）：每年第一个交易日 D，只用 D 之前的数据，每类按时点市值取前 N 只，N 与 v3 相同
（医药 3、科技 6、半导体 6、防御 3、周期 3）；候选为上市满 1 年的个股，先取时点市值前 100。不剔除、不做人工增删。
时点市值 = 快照市值 × D 前一日收盘价 ÷ 快照日（2025-10-24，即冻结日）收盘价，快照写进策略文件，以后行情更新不会改变历史名单。

2026-12-03 初版用“最新收盘价”而不是快照日收盘价做分母，名单会随以后的行情变化；初版和已放弃的规则 S
（相关性 + 成交额打分）存档在 archive/2026-12-03_rejected/pit_old/。

输出：policy_v4m.json（根目录，v4C 规则 + 规则 M，并行候选）、本目录的 policy_v3_pitM.json（v3 的时点对照，研究用）、schedule_M.json。"""
import os, sys, json, copy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE
while not os.path.exists(os.path.join(ROOT, 'policy.json')): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
import pandas as pd
from load import load
import pit
meta, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
V3 = json.load(open(os.path.join(ROOT, 'policy.json')))
V4C = json.load(open(os.path.join(ROOT, 'archive', '2026-12-03_rejected', 'policies', 'policy_v4c.json')))
CUT = pd.Timestamp(V3['cutoff'])
RULE = dict(rule='M', anchor=V3['cutoff'], top=100, min_history=252, first_year=2015,
            n={c: len(pk) for c, pk in V3['picks'].items()},
            mcap={s: round(float(meta.loc[s, 'mcap'])) for s in V3['cats'] if s in meta.index})
S = pit.schedule(fr, RULE, V3['cats'], range(2015, CUT.year + 2))      # 2015 … 2026（冻结后第一年也按同一规则）
S = [e for e in S if pd.Timestamp(e['from']) <= fr['SPY'].index[-1]]
for e in S: print(e['from'], {c: ','.join(v) for c, v in e['picks'].items() if c in ('2', '3', '5')})
json.dump(S, open(os.path.join(HERE, 'schedule_M.json'), 'w'), ensure_ascii=False, indent=1)

def make(P, **kw):
    Q = copy.deepcopy(P); Q.update(picks_schedule=S, pit_rule=RULE, excluded_names=[], picks=copy.deepcopy(S[-1]['picks'])); Q.update(kw); return Q

v4m = make(V4C, name='policy-v4m-2026-12-03', version='v4M', paper_start='2026-12-04',
           note='v4M = v4C 的全部规则（单股 ≤10%、每类每周 2 只、单笔额度 ×3），代表股改为每年 1 月按规则 M（时点市值）重选，'
                '规则与市值快照冻结在 pit_rule，新年份由 pit.py 自动补上。并行候选，前向成绩从 2026-12-04 收盘起算。'
                '来源：research/2026-12-03_pit。')
json.dump(v4m, open(os.path.join(ROOT, 'policy_v4m.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(make(V3, name='policy-v3-pitM', version='v3-pitM', note='v3 的全部规则不变，代表股改为每年按规则 M 重选。只用于衡量选股偏差，不运行。'),
          open(os.path.join(HERE, 'policy_v3_pitM.json'), 'w'), ensure_ascii=False, indent=1)
fixed = set(s for c in ('2', '3', '5') for s in V3['picks'][c])
print('交易类别里与 v3 固定名单重合的比例，按年：', ' '.join(f"{e['from'][:4]} {len(fixed & set(s for c in ('2', '3', '5') for s in e['picks'][c])) / len(fixed):.0%}" for e in S))
