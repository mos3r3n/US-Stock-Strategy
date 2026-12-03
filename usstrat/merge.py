"""Merge an incremental Yahoo download into data/us_prices.json.gz.
usage: python3 merge.py <update.json.gz or .json>
Usage: python3 -m usstrat merge <update.json.gz>
"""
import gzip, json, sys, os, datetime as dt
from .paths import ROOT, PRICES


def main(argv=None):
    """Run the job (argv: command-line arguments without the program name)."""
    argv = sys.argv[1:] if argv is None else list(argv)
    BASE=ROOT; P=PRICES
    upd_path=argv[0]
    U=json.load(gzip.open(upd_path) if upd_path.endswith('.gz') else open(upd_path))
    B=json.load(gzip.open(P))
    day=lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).date()
    K=['o','h','l','c','v','a']; added=0
    for s,u in U['data'].items():
        if s not in B['data']: continue
        b=B['data'][s]
        bd={day(t):i for i,t in enumerate(b['t'])}
        # rescale old adjusted closes if a new dividend changed the adjustment
        ov=[(bd[day(t)],j) for j,t in enumerate(u['t']) if day(t) in bd and u['a'][j] and b['a'][bd[day(t)]]]
        if ov and not s.startswith('^'):
            i,j=ov[0]; ratio=u['a'][j]/b['a'][i]
            if abs(ratio-1)>1e-4: b['a']=[None if v is None else round(v*ratio,4) for v in b['a']]
        cut=min((bd[day(t)] for t in u['t'] if day(t) in bd), default=len(b['t']))
        for k in ['t']+K: b[k]=b[k][:cut]
        for j,t in enumerate(u['t']):
            if u['c'][j] is None: continue
            b['t'].append(t); [b[k].append(u[k][j]) for k in K]; added+=1
    B['fetched']=U['fetched']
    if U.get('earnings'):
        json.dump({'fetched':U['fetched'][:10],'dates':U['earnings']},open(os.path.join(BASE,'data','earnings.json'),'w'),ensure_ascii=False)
    json.dump(B,gzip.open(P,'wt'))
    spy=B['data']['SPY']['t'][-1]
    print('merged rows', added, 'latest SPY bar', day(spy))

if __name__ == '__main__':
    main()
