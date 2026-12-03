"""Point-in-time representatives (2026-12-03, following the external review on point-in-time universes).
Writes v4's policy file and v3's point-in-time comparison version.
Usage (project root): python3 research/2026-12-03_pit/pit_universe.py

Rule M (implemented in pit.py): on the first trading day D of each year, using only data before D, take the N largest
point-in-time market caps per category, N as in v3 (healthcare 3, big tech 6, semis 6, defensive 3, cyclical 3);
eligible = at least one year of prices, within the top 100 by point-in-time market cap. No manual additions or removals.
Point-in-time market cap = snapshot market cap x close before D / close on the snapshot day (2025-10-24, the freeze date).
The snapshot is stored in the policy, so later prices never change past lists.

The first version (2026-12-03) divided by the latest close instead of the snapshot-day close, so its lists drifted with
new prices; that version and the dropped rule S (correlation + dollar-volume score) are in git history (commit 2ec72e6).

Writes: policy_v4.json (project root; v4's sizing rules + rule M, only the list fields are rewritten),
policy_v3_pitM.json in this folder (v3 rules + rule M, research only) and schedule_M.json."""
import os, sys, json, copy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = HERE
while not os.path.exists(os.path.join(ROOT, 'policy.json')): ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
import pandas as pd
from usstrat.data import load
from usstrat import pit
meta, fr, _ = load(os.path.join(ROOT, 'data', 'us_prices.json.gz'))
V3 = json.load(open(os.path.join(ROOT, 'policy.json')))
V4 = json.load(open(os.path.join(ROOT, 'policy_v4.json')))      # v4 的仓位规则（单股 ≤10%、每类 2 只、额度 ×3，原 v4C）；名单在下面重新生成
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

v4 = make(V4, name='policy-v4-2026-12-03', version='v4', paper_start='2026-12-04',
           note='v4 = v4C 的全部规则（单股 ≤10%、每类每周 2 只、单笔额度 ×3），代表股改为每年 1 月按规则 M（时点市值）重选，'
                '规则与市值快照冻结在 pit_rule，新年份由 pit.py 自动补上。并行候选，前向成绩从 2026-12-04 收盘起算。'
                '来源：research/2026-12-03_pit。')
json.dump(v4, open(os.path.join(ROOT, 'policy_v4.json'), 'w'), ensure_ascii=False, indent=1)
json.dump(make(V3, name='policy-v3-pitM', version='v3-pitM', note='v3 的全部规则不变，代表股改为每年按规则 M 重选。只用于衡量选股偏差，不运行。'),
          open(os.path.join(HERE, 'policy_v3_pitM.json'), 'w'), ensure_ascii=False, indent=1)
fixed = set(s for c in ('2', '3', '5') for s in V3['picks'][c])
print('交易类别里与 v3 固定名单重合的比例，按年：', ' '.join(f"{e['from'][:4]} {len(fixed & set(s for c in ('2', '3', '5') for s in e['picks'][c])) / len(fixed):.0%}" for e in S))
