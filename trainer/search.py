"""Grid search and coordinate (one step at a time) search. Results are cached per (policy, window); runs in parallel when workers > 1."""
import os, sys, time
from concurrent.futures import ProcessPoolExecutor
from . import params as PM, evaluate as EV, objective as OB

def _init(root):
    if root not in sys.path: sys.path.insert(0, root)

def _job(args):
    PR, win, settings = args
    return EV.run(PR, win, settings)

class Evaluator:
    def __init__(self, cfg, root, log=print):
        self.cfg, self.windows, self.settings = cfg, cfg['windows'], cfg.get('settings', {})
        self.cache, self.log, self.t0 = {}, log, time.time()
        w = int(self.settings.get('workers', 1) or 1)
        if w <= 0: w = max(1, (os.cpu_count() or 2) - 1)
        self.pool = ProcessPoolExecutor(max_workers=w, initializer=_init, initargs=(root,)) if w > 1 else None

    def close(self):
        if self.pool: self.pool.shutdown()

    def results(self, policies, names):
        """policies: [PR] -> [{window: metrics}]; only uncached (policy, window) pairs are simulated."""
        todo = []
        for PR in policies:
            k = PM.key(PR)
            for n in names:
                if (k, n) not in self.cache and (k, n) not in [(a, b) for a, b, _ in todo]:
                    todo.append((k, n, (PR, self.windows[n], self.settings)))
        outs = list(self.pool.map(_job, [t[2] for t in todo])) if self.pool else [_job(t[2]) for t in todo]
        for (k, n, _), r in zip(todo, outs): self.cache[(k, n)] = r
        return [{n: self.cache[(PM.key(PR), n)] for n in names} for PR in policies]

    def score_names(self):
        return [n for n, w in self.windows.items() if w.get('role') == 'score']

    def score_many(self, labelled, step):
        """labelled: [(label, PR)] -> [(score, reject_reason, label, PR, results)]"""
        names = self.score_names() + ([n for n, w in self.windows.items() if w.get('role') != 'score'] if self.settings.get('report_all_windows') else [])
        res = self.results([P for _, P in labelled], names)
        rows = []
        for (lab, P), r in zip(labelled, res):
            sc, why = OB.score(r, self.windows, self.cfg['objective'])
            rows.append((sc, why, lab, P, r))
            ms = max(r[n]['max_single'] for n in self.score_names())
            dd = min(r[n]['maxdd'] for n in self.score_names())
            self.log(f"{time.time()-self.t0:6.0f}s {step} | {lab} | score {sc:.3f} worst drawdown {dd:.1%} max single stock {ms:.0%}" + (f' | rejected: {why}' if why else ''))
        return rows

def prepare(cfg, P):
    return PM.derive(P, cfg.get('search', {}).get('derive'))

def coordinate(cfg, ev, P0):
    """Coordinate search: at each step try every option on top of the best policy so far and keep the highest score
    (ties go to the option listed first). Steps run in the order written in the YAML."""
    P, log = prepare(cfg, P0), []
    for st in cfg['search']['steps']:
        cands = [(lab, prepare(cfg, PM.apply(P, ch))) for lab, ch in PM.options(st)]
        rows = ev.score_many(cands, st['name'])
        best = None
        for row in rows:
            log.append(dict(step=st['name'], option=row[2], score=row[0], rejected=row[1], **flat(row[4])))
            if best is None or row[0] > best[0] + 1e-9: best = row
        if best[0] == float('-inf'):
            ev.log(f">> {st['name']}: every option breaks a constraint, keeping the current parameters"); continue
        ev.log(f">> {st['name']}: picked {best[2]}"); P = best[3]
    return P, log

def grid(cfg, ev, P0):
    """Full grid: evaluate the cartesian product of search.grid and return the best."""
    cands = [(lab, prepare(cfg, PM.apply(P0, ch))) for lab, ch in PM.options({'grid': cfg['search']['grid']})]
    rows = ev.score_many(cands, 'grid')
    log = [dict(step='grid', option=r[2], score=r[0], rejected=r[1], **flat(r[4])) for r in rows]
    best = max(rows, key=lambda r: r[0])
    ev.log(f'>> best in grid: {best[2]} (score {best[0]:.3f})')
    return best[3], log

def flat(res):
    return {f'{m}|{n}': v for n, r in res.items() for m, v in r.items() if m in EV.METRICS}
