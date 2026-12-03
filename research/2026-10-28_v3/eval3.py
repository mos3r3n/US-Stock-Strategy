import json,sys,pandas as pd
from load import load
import portfolio as PF
m,fr,_=load(); last=fr['SPY'].index[-1]; CUT=pd.Timestamp('2025-10-24')
W=[('训练期全段','2015-01-02',CUT),('2015-2018','2015-01-02','2018-12-31'),('2019-2022','2019-01-02','2022-12-30'),('2023-2025.10','2023-01-03',CUT),('封存期(近1年)','2025-10-27',last)]
PR=json.load(open(sys.argv[1])); rows=[]
for n,a,b in W:
    E,P,O=PF.simulate(fr,pd.Timestamp(a),pd.Timestamp(b),PR=PR,rule=PR['exclude_rule'],select=PR['select'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'])
    s=PF.stats(E); rows.append(dict(variant=sys.argv[2],window=n,**{k:float(v) for k,v in s.items()},trades=len(P)))
pd.DataFrame(rows).to_csv(sys.argv[3],index=False); print(pd.DataFrame(rows)[['window','cagr','sharpe','maxdd','vol','trades']].round(3).to_string(index=False))
