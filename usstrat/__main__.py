"""Command line for the daily jobs.

    python3 -m usstrat merge   <us_prices_update.json.gz>      merge a Yahoo update into data/us_prices.json.gz
    python3 -m usstrat report  [policy file] [output folder]    full report for one policy (default: policy.json -> dash/)
    python3 -m usstrat compare                                  v3 vs v4 side by side -> dash/v4_*.json
    python3 -m usstrat check   [update file]                    risk alerts -> dash/alerts.json
    python3 -m usstrat context [update file]                    volume and macro context, reminders
    python3 -m usstrat run     <us_prices_update.json.gz>       all of the above in order (what run.sh does)

Research and training live elsewhere: `python3 -m trainer`, research/*, tools/*."""
import sys

def run(argv):
    """merge -> v3 report -> v4 report -> compare -> check -> context; v4 / context failures only warn (as run.sh)."""
    from . import merge, report, compare, alerts, context
    if not argv: sys.exit('usage: python3 -m usstrat run <us_prices_update.json.gz>')
    merge.main(argv[:1]); report.main([])
    for name, fn in [('v4 report', lambda: report.main(['policy_v4.json', 'dash/v4'])), ('compare', lambda: compare.main([]))]:
        try: fn()
        except Exception as e: print(f'WARNING: {name} failed ({e})')
    alerts.main(argv[:1])
    try: context.main(argv[:1])
    except Exception as e: print(f'WARNING: context failed ({e})')

def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if not argv or argv[0] in ('-h', '--help', 'help'):
        print(__doc__); return
    cmd, rest = argv[0], argv[1:]
    if cmd == 'run': return run(rest)
    mod = {'merge': 'merge', 'report': 'report', 'compare': 'compare', 'check': 'alerts', 'context': 'context'}.get(cmd)
    if not mod: sys.exit(f'unknown command {cmd!r}; see python3 -m usstrat --help')
    import importlib
    importlib.import_module(f'.{mod}', __package__).main(rest)

if __name__ == '__main__':
    main()
