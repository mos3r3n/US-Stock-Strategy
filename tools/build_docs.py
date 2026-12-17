"""Build the docs site (Sphinx) in Chinese (docs/ -> docs/_build/html) and English (docs/en/ -> docs/_build/html/en);
a button in the header switches between the two. No conf.py is needed: every setting is in SETTINGS / SETTINGS_EN
below and passed to Sphinx as confoverrides.

    python3 tools/build_docs.py          # build docs/_build/html (open docs/_build/html/index.html)
    python3 tools/build_docs.py --open   # build, then open it in the browser (this is what Docs.command runs)

Requires: python3 -m pip install --user -r docs/requirements.txt"""
import argparse, os, shutil, subprocess, sys, webbrowser
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOCS = os.path.join(ROOT, 'docs')
OUT = os.path.join(DOCS, '_build', 'html')
sys.path.insert(0, ROOT)                          # autodoc imports the core modules and trainer
sys.path.insert(0, os.path.join(DOCS, '_ext'))    # the gen_results extension

GITHUB = 'https://github.com/mos3r3n/US-Stock-Strategy'
GITHUB_SVG = ('<svg stroke="currentColor" fill="currentColor" stroke-width="0" viewBox="0 0 16 16"><path fill-rule="evenodd" '
              'd="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"></path></svg>')
def theme_options(src_dir):
    return {'navigation_with_keys': True, 'source_repository': GITHUB + '/', 'source_branch': 'main', 'source_directory': src_dir,
            'top_of_page_buttons': ['view'],
            'footer_icons': [{'name': 'GitHub', 'url': GITHUB, 'html': GITHUB_SVG, 'class': ''}]}

SETTINGS = dict(
    project='美股周度回调策略', author='US-Stock-Strategy', copyright='2026 · 仅供研究参考，不构成投资建议',
    language='zh_CN',
    extensions=['myst_parser', 'sphinx.ext.autodoc', 'sphinx.ext.napoleon', 'sphinx.ext.viewcode', 'gen_results'],
    source_suffix={'.md': 'markdown', '.rst': 'restructuredtext'},
    myst_enable_extensions=['colon_fence', 'deflist', 'attrs_inline'], myst_heading_anchors=3,
    exclude_patterns=['_build', '_generated', 'en', 'requirements.txt', 'Thumbs.db', '.DS_Store'],
    suppress_warnings=['myst.xref_missing', 'myst.header'],
    autodoc_member_order='bysource',
    html_theme='furo', html_title='美股周度回调策略', html_static_path=['_static'], html_css_files=['custom.css'], html_js_files=['gen/d3.min.js', 'gen/curves.js', 'charts.js', 'strat.js', 'lang.js'],
    html_last_updated_fmt='%Y-%m-%d', html_theme_options=theme_options('docs/'),
)

# English site: same settings, its own sources (docs/en), shared static files (docs/_static) plus its generated ones (docs/en/_static)
SETTINGS_EN = dict(SETTINGS, project='US weekly pullback strategy', html_title='US weekly pullback strategy', language='en',
                   copyright='2026 · For research only, not investment advice', html_static_path=['../_static', '_static'], html_theme_options=theme_options('docs/en/'),
                   exclude_patterns=['_build', '_generated', 'Thumbs.db', '.DS_Store'])

def build(src, out, settings, quiet):
    from sphinx.application import Sphinx
    os.makedirs(os.path.join(src, '_static'), exist_ok=True)
    app = Sphinx(src, None, out, os.path.join(DOCS, '_build', 'doctrees', os.path.basename(out)), 'html',
                 confoverrides=settings, status=None if quiet else sys.stdout, warningiserror=False, freshenv=True)
    app.build(); return app.statuscode

def main():
    ap = argparse.ArgumentParser(description='Build the docs site (Chinese and English)')
    ap.add_argument('--open', action='store_true', help='open in the browser after building')
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--lang', choices=['all', 'zh', 'en'], default='all', help='which site to build (default: both)')
    a = ap.parse_args()
    try:
        import sphinx  # noqa: F401
    except ImportError:
        sys.exit('Sphinx is missing: python3 -m pip install --user -r docs/requirements.txt')
    code = 0
    if a.lang in ('all', 'zh'):
        shutil.rmtree(os.path.join(DOCS, '_build'), ignore_errors=True)   # build folder is recreated each time so renamed pages leave nothing behind
        code = build(DOCS, OUT, SETTINGS, a.quiet)
    if a.lang == 'en':
        code = build(os.path.join(DOCS, 'en'), os.path.join(OUT, 'en'), SETTINGS_EN, a.quiet)
    elif a.lang == 'all' and os.path.isdir(os.path.join(DOCS, 'en')):
        # a second Sphinx app in the same process re-registers every node type; build English in a fresh process instead
        code = subprocess.run([sys.executable, os.path.abspath(__file__), '--lang', 'en'] + (['--quiet'] if a.quiet else [])).returncode or code
        return sys.exit(code) if not a.open else _open(code)
    if a.lang != 'en':
        print('docs: ' + os.path.relpath(os.path.join(OUT, 'index.html'), ROOT) + '  (English: ' + os.path.relpath(os.path.join(OUT, 'en', 'index.html'), ROOT) + ')')
    _open(code) if a.open else sys.exit(code)

def _open(code):
    idx = os.path.join(OUT, 'index.html')
    print('docs: ' + os.path.relpath(idx, ROOT) + '  (English: ' + os.path.relpath(os.path.join(OUT, 'en', 'index.html'), ROOT) + ')')
    if sys.platform == 'darwin': subprocess.run(['open', idx])
    else: webbrowser.open('file://' + idx)
    sys.exit(code)

if __name__ == '__main__':
    main()
