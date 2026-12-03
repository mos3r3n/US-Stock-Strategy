"""Print fetch_recent.js with its placeholders filled, ready to paste into a browser console.
usage (in the project folder):  python3 tools/fill_fetch.py [days] > /tmp/fetch.js
Then open https://query1.finance.yahoo.com/v8/finance/chart/SPY in a browser, open the developer console,
paste the script and run it: it downloads us_prices_update.json.gz. Finish with  bash run.sh ~/Downloads/us_prices_update.json.gz"""
import gzip, json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def fill(days=7):
    """Return fetch_recent.js with SYMS / REPS / DAYS / DOWNLOAD filled in, wrapped for a browser console."""
    syms = list(json.load(gzip.open(os.path.join(ROOT, 'data', 'us_prices.json.gz')))['data'])
    pol = json.load(open(os.path.join(ROOT, 'policy.json')))
    reps = [s for c in sorted(pol['picks']) for s in pol['picks'][c]]
    js = open(os.path.join(ROOT, 'fetch_recent.js')).read()
    js = js.replace('__SYMS__', json.dumps(syms)).replace('__REPS__', json.dumps(reps)).replace('__DAYS__', str(days)).replace('__DOWNLOAD__', 'true')
    # console-friendly: wrap in an async function so top-level await and the final expression work everywhere
    lines = js.rstrip().split('\n'); last = lines[-1]
    return ('(async () => {\n' + '\n'.join(lines[:-1]) + '\nconst __r = ' + last.rstrip(';') + ';\nconsole.log(__r); return __r;\n})();')

if __name__ == '__main__':
    print(fill(int(sys.argv[1]) if len(sys.argv) > 1 else 7))
