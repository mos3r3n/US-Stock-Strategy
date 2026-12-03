"""在 Mac 上离线查看仪表板：把 ``dash/index.html``（与 Claude 仪表板同一份页面代码）、``dash/*.json`` 数据、d3
和一个小的运行时（模拟 Claude 仪表板的 ``dash.data`` / ``dash.onData`` 等接口）打包成一个独立的 HTML 文件::

    python3 tools/build_dashboard.py              # 生成 dashboard.html，双击或 open dashboard.html 打开
    python3 tools/build_dashboard.py --open       # 生成后用默认浏览器打开
    python3 tools/build_dashboard.py --serve 8765 # 本地服务：每次刷新页面都读取最新的 dash/*.json

不联网、不上传任何东西；数据就是项目文件夹里的 ``dash/*.json`` 文件（每日检查会写回最新版本）。"""
import argparse, glob, http.server, json, os, subprocess, sys, webbrowser
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D3 = os.path.join(ROOT, 'tools', 'vendor', 'd3.v7.9.0.min.js')

TOKENS = """
:root { color-scheme: light dark;
  --font-anthropic-sans: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", "Segoe UI", sans-serif;
  --font-anthropic-serif: "Songti SC", Georgia, "Times New Roman", serif;
  --cds-font-size-caption: 12.5px; --cds-font-size-body: 14.5px; --cds-font-size-heading: 16px; --cds-font-size-title: 26px; --cds-font-weight-medium: 600;
  --cds-gap-xs: 4px; --cds-gap-sm: 8px; --cds-gap-md: 12px; --cds-gap-lg: 20px;
  --cds-pad-xs: 4px; --cds-pad-sm: 8px; --cds-pad-md: 12px; --cds-pad-lg: 18px; --cds-radius: 8px; --cds-dur-slow: .3s;
  --color-bg: #faf9f5; --color-panel: #ffffff; --color-fg: #1f1e1c; --color-fg-muted: #6b6965; --color-border-line: #e4e1d8;
  --color-ok: #2e7d4f; --color-bad: #b3412f; --color-warn: #a86b12;
  --cds-border: #d9d5cb; --cds-surface-popover: #ffffff; --cds-shadow-popover: 0 4px 16px rgba(0,0,0,.12); --cds-text-secondary: #6b6965;
  --cds-chart-axis: #b9b5ab; --cds-chart-grid: #ece9e1; --cds-chart-muted: #9a968c; --cds-chart-reference: #8a867c; }
@media (prefers-color-scheme: dark) { :root {
  --color-bg: #1c1b19; --color-panel: #262522; --color-fg: #ecebe6; --color-fg-muted: #a5a29a; --color-border-line: #3a3834;
  --color-ok: #6cc28f; --color-bad: #ef8a76; --color-warn: #e0b157;
  --cds-border: #45423d; --cds-surface-popover: #2f2e2a; --cds-shadow-popover: 0 4px 16px rgba(0,0,0,.5); --cds-text-secondary: #a5a29a;
  --cds-chart-axis: #6c6962; --cds-chart-grid: #34322e; --cds-chart-muted: #8c897f; --cds-chart-reference: #8c897f; } }
html, body { margin: 0; background: var(--color-bg); color: var(--color-fg); font-family: var(--font-anthropic-sans); }
#dash-root { max-width: 1180px; margin: 0 auto; padding: 24px 16px 48px; }
[hidden] { display: none !important; }
.lc-bar { max-width: 1180px; margin: 0 auto; padding: 10px 16px 0; font-size: 12px; color: var(--color-fg-muted); }
"""

# 运行时：实现页面用到的 dash.* 接口（data / onData / calc / colors / params / setParams / resetParams / setLink）
RUNTIME = r"""
(() => {
  const DATA = window.__DASH_DATA__, calcs = {}, subs = []; let params = {};
  try { params = JSON.parse(decodeURIComponent((location.hash.split('?')[1] || '').replace(/^p=/, '')) || '{}'); } catch (e) { params = {}; }
  const rowsOf = (id) => { const d = dash.data(id); return d.status === 'ok' ? d.data : []; };
  // the Claude host fills simple marked values (data-source + data-field + data-row / data-where) that no script writes
  const fill = () => document.querySelectorAll('[data-source][data-field]').forEach((el) => {
    if (el.children.length || (el.textContent.trim() !== '—' && el.textContent.trim() !== '')) return;
    const id = el.dataset.source; if (id.includes(' ')) return;
    const d = dash.data(id); if (d.status !== 'ok' || !Array.isArray(d.data)) return;
    let r = null;
    if (el.dataset.row != null) r = d.data[+el.dataset.row];
    else if (el.dataset.where) { const conds = el.dataset.where.split('&').map((c) => c.split('=').map(decodeURIComponent));
      r = d.data.find((x) => conds.every(([k, v]) => String(x[k]) === v)); }
    if (r && r[el.dataset.field] != null) el.textContent = String(r[el.dataset.field]);
  });
  const notify = () => { subs.forEach((f) => { try { f(); } catch (e) { console.error(e); } }); fill(); };
  document.addEventListener('DOMContentLoaded', fill);
  window.dash = {
    colors: ['#3b73b9', '#d0743c', '#3f9a6b', '#8d5fbf', '#c2477d', '#7f8c2d', '#2a9fb0', '#9a6b3f'],
    data(id) {
      if (calcs[id]) {
        const c = calcs[id]; let v;
        try { v = c.fn(...c.inputs.map((i) => { const d = dash.data(i); return d.status === 'ok' ? d.data : []; })); }
        catch (e) { console.error('calc ' + id, e); return { status: 'error', data: null, message: String(e) }; }
        return { status: 'ok', data: v, columns: Array.isArray(v) && v.length ? Object.keys(v[0]) : [], meta: {} };
      }
      if (!(id in DATA)) return { status: 'missing', data: [], columns: [], meta: {} };
      const v = DATA[id];
      return { status: 'ok', data: v, columns: Array.isArray(v) && v.length && typeof v[0] === 'object' ? Object.keys(v[0]) : [], meta: {} };
    },
    onData(fn) { subs.push(fn); try { fn(); } catch (e) { console.error(e); } },
    calc(id, spec) { calcs[id] = spec; },
    loader() {}, refresh() {}, draw() {},
    params() { return { ...params }; },
    setParams(o) { for (const [k, v] of Object.entries(o || {})) { if (v == null) delete params[k]; else params[k] = v; } notify(); },
    resetParams() { params = {}; notify(); },
    setLink(name) { history.replaceState(null, '', '#' + name); },
  };
  let t; window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(notify, 150); });
})();
"""

def load_data():
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, 'dash', '*.json'))):
        out[os.path.splitext(os.path.basename(p))[0]] = json.load(open(p, encoding='utf-8'))
    return out

def build():
    page = open(os.path.join(ROOT, 'dash', 'index.html'), encoding='utf-8').read()
    data = load_data()
    asof = (data.get('meta') or [{}])[0].get('asof', '?')
    js_data = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    d3 = open(D3, encoding='utf-8').read()
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>美股策略周报（本地）</title>
<style>{TOKENS}</style>
<script>{d3}</script>
<script>window.__DASH_DATA__ = {js_data};</script>
<script>{RUNTIME}</script>
</head><body>
<div class="lc-bar">本地离线版 · 数据截至 {asof} 收盘 · 由 tools/build_dashboard.py 从项目文件夹生成 · 仅供研究参考，不构成投资建议</div>
<div id="dash-root">
{page}
</div>
</body></html>"""

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=os.path.join(ROOT, 'dashboard.html'))
    ap.add_argument('--open', action='store_true', help='生成后用默认浏览器打开')
    ap.add_argument('--serve', type=int, metavar='PORT', help='启动本地服务（只监听 127.0.0.1），每次刷新都读最新数据')
    a = ap.parse_args()
    if a.serve:
        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                body = build().encode('utf-8')
                self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            def log_message(self, *x): pass
        url = f'http://127.0.0.1:{a.serve}/'
        print(f'仪表板：{url}（Ctrl+C 停止）'); webbrowser.open(url)
        http.server.ThreadingHTTPServer(('127.0.0.1', a.serve), H).serve_forever(); return
    html = build(); open(a.out, 'w', encoding='utf-8').write(html)
    print(f'已生成 {os.path.relpath(a.out, ROOT)}（{len(html) / 1024:.0f} KB）')
    if a.open:
        if sys.platform == 'darwin': subprocess.run(['open', a.out])
        else: webbrowser.open('file://' + os.path.abspath(a.out))

if __name__ == '__main__':
    main()
