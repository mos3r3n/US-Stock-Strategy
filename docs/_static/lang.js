// Language switch in the header: links that open the same page on the other sites.
// Sites: Simplified Chinese is the build root, English is built into en/, Traditional Chinese into zh-tw/
// (tools/build_docs.py; the zh-tw copy of this file is converted to Traditional characters too). Works with file:// too.
(() => {
  const SITES = [
    { id: 'zh', dir: '', label: '简体', lang: 'zh-CN', title: '简体中文' },
    { id: 'tw', dir: 'zh-tw/', label: '繁體', lang: 'zh-TW', title: '繁體中文' },
    { id: 'en', dir: 'en/', label: 'English', lang: 'en', title: 'English' },
  ];
  function current() {
    const l = (document.documentElement.lang || '').toLowerCase();
    if (l.startsWith('en')) return 'en';
    if (l === 'zh-tw' || l === 'zh-hant' || l === 'zh-hk') return 'tw';
    return 'zh';
  }
  function init() {
    const cur = current();
    const rootRel = document.documentElement.dataset.content_root || (window.DOCUMENTATION_OPTIONS && DOCUMENTATION_OPTIONS.URL_ROOT) || './';
    const root = new URL(rootRel, location.href);                              // root of the current site
    const rel = location.href.slice(root.href.length).split('#')[0] || 'index.html';
    const base = cur === 'zh' ? root : new URL('../', root);                    // root of the Simplified site
    const box = document.createElement('span');
    box.className = 'lang-switch-group';
    for (const s of SITES) {
      if (s.id === cur) continue;
      const a = document.createElement('a');
      a.className = 'lang-switch'; a.href = new URL(s.dir + rel, base).href; a.lang = s.lang;
      a.textContent = s.label; a.title = s.title;
      box.appendChild(a);
    }
    const slot = document.querySelector('.content-icon-container') || document.querySelector('.theme-toggle-container') || document.body;
    slot.prepend(box);
    const mob = document.querySelector('.header-right');                       // furo's mobile header has its own icon row
    if (mob) mob.prepend(box.cloneNode(true));
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
