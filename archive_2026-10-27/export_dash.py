import json,numpy as np,pandas as pd,sys
from load import load

import os
BASE=os.path.dirname(os.path.abspath(__file__))
path=sys.argv[1] if len(sys.argv)>1 else os.path.join(BASE,'data','us_prices.json.gz')
m,fr,fetched=load(path)
O=os.path.join(BASE,'dash')+'/'
R=json.load(open(os.path.join(BASE,'report.json'))); PR=json.load(open(os.path.join(BASE,'params.json')))
def r4(x): return None if x is None or (isinstance(x,float) and not np.isfinite(x)) else round(float(x),4)
def r2(x): return round(float(x),2)
reps=[]; trades=[]
for x in R['reps']:
    g=x['ranges']; p=x['plan']; c=x['check']
    trend=('站上' if x['above50'] else '跌破')+'50日线·'+('站上' if x['above200'] else '跌破')+'200日线'
    lo_ok=c['actual_low']>=c['min10']; hi_ok=c['actual_high']<=c['max90']
    chk='在80%区间内' if lo_ok and hi_ok else ('跌破下沿' if not lo_ok and hi_ok else ('突破上沿' if lo_ok else '上下沿均被突破'))
    tr=[t for t in x['trades'] if t['status'] not in ('挂单中','待挂单','满仓跳过') and 'exit' in t]
    for t in x['trades']:
        if t['status'] in ('满仓跳过','挂单中') or 'exit' not in t: continue
        ret=(t['exit']/t['buy']-1-0.001) if 'exit' in t else None
        trades.append(dict(id=f"{x['s']}-{t['t']}",s=x['s'],signal=t['t'],status=t['status'],buy=r2(t['buy']),fill_date=t.get('fill_date'),
                           tp=r2(t['tp']) if 'tp' in t else None,sl=r2(t['sl']) if 'sl' in t else None,
                           exit=r2(t['exit']) if 'exit' in t else None,exit_date=t.get('exit_date'),ret=r4(ret)))
    rets=[t['exit']/t['buy']-1-0.001 for t in tr if 'exit' in t]
    reps.append(dict(s=x['s'],cn=x['cn'],name=x['name'],cat=int(x['cat']),catname=PR['catname'][x['cat']],industry=x['industry'],
        price=r2(x['price']),wk=r4(x['wk']),m1=r4(x['m1']),ytd=r4(x['ytd']),vs_spy=r4(x['vs_spy']),vol_ann=r4(x['vol_ann']),trend=trend,
        w_lo=r2(g['5']['min10']),w_lo50=r2(g['5']['min50']),w_hi50=r2(g['5']['max50']),w_hi=r2(g['5']['max90']),
        m_lo=r2(g['21']['min10']),m_lo50=r2(g['21']['min50']),m_hi50=r2(g['21']['max50']),m_hi=r2(g['21']['max90']),
        q_lo=r2(g['63']['min10']),q_lo50=r2(g['63']['min50']),q_hi50=r2(g['63']['max50']),q_hi=r2(g['63']['max90']),
        buy=r2(p['buy']),buy_pct=r4(p['buy_pct']),tp=r2(p['tp']),tp_pct=r4(p['tp_pct']),sl=r2(p['sl']),sl_pct=r4(p['sl_pct']),
        slt=r2(p['sl_tight']),slt_pct=r4(p['sl_tight_pct']),p_fill=r4(p['p_fill']),
        p_tp_w=r4(p['touch']['5']['tp']),p_tp_m=r4(p['touch']['21']['tp']),p_tp_q=r4(p['touch']['63']['tp']),
        p_sl_q=r4(p['touch']['63']['sl']),p_slt_q=r4(p['p_sl_tight']['63']),
        cat_tp=r4(PR['probs'][x['cat']]['p_tp']),cat_sl=r4(PR['probs'][x['cat']]['p_sl']),cat_mean=r4(PR['probs'][x['cat']]['mean']),
        cat_tp_t=r4(PR['probs_tight'][x['cat']]['p_tp']),cat_sl_t=r4(PR['probs_tight'][x['cat']]['p_sl']),
        chk_base=r2(c['base']),chk_lo=r2(c['min10']),chk_hi=r2(c['max90']),chk_low=r2(c['actual_low']),chk_high=r2(c['actual_high']),chk=chk,
        tr_n=len(tr),tr_skip=sum(t['status']=='满仓跳过' for t in x['trades']),holding=x['holding'],pending=x['pending'],next_order=x['rec'],rank=x['rank'],earn=(x['earn'].split('/')[0] if x['earn'] else '—'),earn_note=(lambda d: ('下周发财报' if 1<=d<=8 else ('两周内发财报' if 8<d<=15 else ''))) ((pd.Timestamp(x['earn'].split('/')[0])-pd.Timestamp(R['asof'])).days if x['earn'] else 99),weight=r4(x['weight']),slot=r2(x['slot']),next_shares=x['next_shares'],next_amt=r2(x['next_amt']),pos_shares=x['pos_shares'],pos_cost=r2(x['pos_cost']),pos_value=r2(x['pos_value']),pos_pnl=r2(x['pos_value']-x['pos_cost']),tr_open=sum(t['status']=='持仓中' for t in tr),tr_tp=sum(t['status']=='止盈' for t in tr),
        tr_sl=sum(t['status']=='止损' for t in tr),tr_ret=r4(np.mean(rets)) if rets else None))
cats=[]
H=PR['holdout_trades']; TS=json.load(open(os.path.join(BASE,'trade_stats.json')))
for k,c in R['cats'].items():
    dt_=TS['cats'].get(k,{}).get('训练期',{}); ho_=TS['cats'].get(k,{}).get('封存期',{})
    cats.append(dict(cat=int(k),name=c['name'],n=c['n'],wk=r4(c['wk']),m1=r4(c['m1']),ytd=r4(c['ytd']),breadth=r4(c['breadth']),
        top='、'.join(f"{PR['cn'][z]}({z})" for z in c['top']),bottom='、'.join(f"{PR['cn'][z]}({z})" for z in c['bottom']),picks='、'.join(f"{PR['cn'][z]}({z})" for z in c['picks']),
        traded=('交易' if PR['cat_weight'].get(k,0)>0 else '不交易·改用SPY'),dev_n=dt_.get('n'),dev_tp=r4(dt_.get('p_tp')),dev_sl=r4(dt_.get('p_sl')),dev_mean=r4(dt_.get('mean')),
        ho_n=ho_.get('n'),ho_tp=r4(ho_.get('p_tp')),ho_sl=r4(ho_.get('p_sl')),ho_mean=r4(ho_.get('mean')),
        bh_dev=r4(PR['dev_buyhold'][k]['mean']),bh_ho=r4(H['buyhold'][k]['mean'])))
lab={'SPY':'标普500 ETF','QQQ':'纳指100 ETF','^VIX':'VIX 恐慌指数','^TNX':'10年期美债收益率'}
market=[dict(sym=s,label=lab[s],last=r2(v['last']),wk=r4(v['wk']),m1=r4(v['m1']),ytd=r4(v['ytd'])) for s,v in R['mkt'].items()]
TS=json.load(open(os.path.join(BASE,'trade_stats.json')))
strategy=[{k:(r4(v) if isinstance(v,float) else v) for k,v in r.items()} for r in TS['strategy']]
cov=[]
for c in R['coverage']:
    if c['window']=='近3个月' and c['H']=='1季': continue
    cov.append(dict(id=f"{c['window']}|{c['group']}|{c['H']}",window=c['window'],group=c['group'],H=c['H'],
        hi10=r4(c['max≤q10']),hi50=r4(c['max≤q50']),hi90=r4(c['max≤q90']),lo10=r4(c['min浅于q10']),lo50=r4(c['min浅于q50']),lo90=r4(c['min浅于q90']),n=int(c['n'])))
prices=[]
for x in R['reps']:
    d=fr[x['s']].Craw.iloc[-130:]
    prices += [dict(s=x['s'],date=str(i.date()),close=r2(v)) for i,v in d.items()]
meta=[dict(tp_fixed=PR['tp_fixed'],sl_fixed=PR['sl_fixed'],tech_w=PR['cat_weight']['2'],other_w=PR['cat_weight']['3'],sleeve=PR['spy_sleeve'],slot_mult=PR['slot_mult'],spy_frac=PR['spy_frac'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'],asof=R['asof'],prev=R['prev'],cutoff=R['cutoff'],hold6=R['hold6'],hold3=R['hold3'],data_start='2020-07-01',dev_start='2021-01-01',
           entry_a=PR['entry_a'],capital=PR.get('capital',90000),max_positions=PR.get('max_positions',3),tp_b=PR['tp_b'],sl_c=PR['sl_c'],sl_c_tight=PR['sl_c_tight'],hold=PR['hold'],universe_n=len(PR['universe']),
           n_reps=len(reps),fetched=fetched[:10])]
pt=R['port']; portfolio=[dict(spy_core=r2(pt['spy_core']),spy_value=r2(pt['spy_value']),regime=pt['regime'],capital=r2(pt['capital']),equity=r2(pt['equity']),cash=r2(pt['cash']),interest=r2(pt['interest']),rate=r4(pt['rate']/100),month_used=pt['month_used'],monthly_max=pt['monthly_max'],weekly_k=pt['weekly_k'],excluded=pt['excluded'],invested=r2(pt['invested']),ret=r4(pt['ret']),maxdd=r4(pt['maxdd']),n_open=pt['n_open'],start=pt['start'],
     next_total=r2(sum(x['next_amt'] for x in R['reps'])))]
PS=pd.read_csv(os.path.join(BASE,'port_stats.csv'))
port_stats=[dict(id=f"{r.period}-{r.variant}",period=r.period,variant=r.variant,total=r4(r.total),cagr=r4(r.cagr),vol=r4(r.vol),maxdd=r4(r.maxdd),sharpe=r4(r.sharpe),util=r4(r.util),interest=r2(r.interest)) for r in PS.itertuples()]
import portfolio as PF, live as LV
from config import HOLD6
E,_,_=PF.simulate(fr,HOLD6,fr['SPY'].index[-1],capital=pt['capital'],rule=PR['exclude_rule'],select=PR['select'],weekly_k=PR['weekly_k'],monthly_max=PR['monthly_max'])
spy=fr['SPY'].C.reindex(E.index); eqrows=[dict(date=str(i.date()),strategy=r2(v),spy=r2(pt['capital']*spy[i]/spy.iloc[0])) for i,v in E.equity.items()]
for name,rows in dict(portfolio=portfolio,port_stats=port_stats,equity=eqrows,reps=reps,cats=cats,market=market,strategy=strategy,coverage=cov,prices=prices,trades=trades,meta=meta).items():
    json.dump(rows,open(O+name+'.json','w'),ensure_ascii=False)
print({k:len(v) for k,v in dict(reps=reps,cats=cats,market=market,strategy=strategy,coverage=cov,prices=prices,trades=trades,meta=meta).items()})
