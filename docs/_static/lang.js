// Language switch: a "中文 / English" link in the header that opens the same page on the other site.
// The Chinese site is the build root; the English site is built into en/ (tools/build_docs.py). Works with file:// too.
(() => {
  function init() {
    const html = document.documentElement;
    const isEn = (html.lang || '').toLowerCase().startsWith('en');
    const rootRel = html.dataset.content_root || (window.DOCUMENTATION_OPTIONS && DOCUMENTATION_OPTIONS.URL_ROOT) || './';
    const root = new URL(rootRel, location.href);                 // root of the current site
    const rel = location.href.slice(root.href.length).split('#')[0] || 'index.html';
    const target = isEn ? new URL('../' + rel, root) : new URL('en/' + rel, root);
    const a = document.createElement('a');
    a.className = 'lang-switch'; a.href = target.href; a.lang = isEn ? 'zh-CN' : 'en';
    a.textContent = isEn ? '中文' : 'English';
    a.title = isEn ? '切换到中文' : 'Switch to English';
    const slot = document.querySelector('.content-icon-container') || document.querySelector('.theme-toggle-container') || document.body;
    slot.prepend(a);
    // mobile header (furo) has its own icon row
    const mob = document.querySelector('.header-right');
    if (mob) { const b = a.cloneNode(true); mob.prepend(b); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
