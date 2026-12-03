"""构建文档站（Sphinx），首页显示最新结果。不需要 docs/conf.py：设置都在下面的 SETTINGS 里。

    python3 tools/build_docs.py          # 生成 docs/_build/html，打开 docs/_build/html/index.html
    python3 tools/build_docs.py --open   # 生成后用浏览器打开（Docs.command 就是这条命令）

需要：python3 -m pip install --user -r docs/requirements.txt"""
import argparse, os, shutil, subprocess, sys, webbrowser
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOCS = os.path.join(ROOT, 'docs')
OUT = os.path.join(DOCS, '_build', 'html')
sys.path.insert(0, ROOT)                          # autodoc 导入核心模块与 trainer
sys.path.insert(0, os.path.join(DOCS, '_ext'))    # gen_results 扩展

SETTINGS = dict(
    project='美股周度回调策略', author='US-Stock-Strategy', copyright='2026 · 仅供研究参考，不构成投资建议',
    language='zh_CN',
    extensions=['myst_parser', 'sphinx.ext.autodoc', 'sphinx.ext.napoleon', 'sphinx.ext.viewcode', 'gen_results'],
    source_suffix={'.md': 'markdown', '.rst': 'restructuredtext'},
    myst_enable_extensions=['colon_fence', 'deflist', 'attrs_inline'], myst_heading_anchors=3,
    exclude_patterns=['_build', '_generated', 'requirements.txt', 'Thumbs.db', '.DS_Store'],
    suppress_warnings=['myst.xref_missing', 'myst.header'],
    autodoc_member_order='bysource',
    html_theme='furo', html_title='美股周度回调策略', html_static_path=['_static'], html_css_files=['custom.css'], html_js_files=['gen/d3.min.js', 'gen/curves.js', 'charts.js', 'strat.js'],
    html_last_updated_fmt='%Y-%m-%d', html_theme_options={'navigation_with_keys': True},
)

def main():
    ap = argparse.ArgumentParser(description='构建文档站')
    ap.add_argument('--open', action='store_true', help='生成后用浏览器打开')
    ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args()
    try:
        from sphinx.application import Sphinx
    except ImportError:
        sys.exit('缺少 Sphinx：python3 -m pip install --user -r docs/requirements.txt')
    shutil.rmtree(os.path.join(DOCS, '_build'), ignore_errors=True)   # 生成目录，每次重建，避免改名后留下旧页面
    app = Sphinx(DOCS, None, OUT, os.path.join(DOCS, '_build', 'doctrees'), 'html',
                 confoverrides=SETTINGS, status=None if a.quiet else sys.stdout, warningiserror=False, freshenv=True)
    app.build()
    idx = os.path.join(OUT, 'index.html'); print('文档：' + os.path.relpath(idx, ROOT))
    if a.open:
        if sys.platform == 'darwin': subprocess.run(['open', idx])
        else: webbrowser.open('file://' + idx)
    sys.exit(app.statuscode)

if __name__ == '__main__':
    main()
