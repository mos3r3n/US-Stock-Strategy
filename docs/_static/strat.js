// v3 / v4 切换：页面里有 <div class="strat" data-strat="..."> 时，在正文顶部放一组按钮，只显示选中的策略。
// 选择记在浏览器里（localStorage，读写失败时默认 v3），换页后保持。
(() => {
  const NAMES = { v3: 'v3（在用）', v4: 'v4（候选）' };
  const KEY = 'us-strategy-strat';
  const get = () => { try { return localStorage.getItem(KEY) || 'v3'; } catch (e) { return 'v3'; } };
  const set = (v) => { try { localStorage.setItem(KEY, v); } catch (e) { /* 隐私模式等 */ } };
  function apply(v) {
    document.querySelectorAll('.strat').forEach((el) => { el.hidden = el.dataset.strat !== v; });
    document.querySelectorAll('.strat-switch button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.s === v)));
  }
  function init() {
    const blocks = document.querySelectorAll('.strat');
    if (!blocks.length) return;
    const ids = [...new Set([...blocks].map((b) => b.dataset.strat))];
    const bar = document.createElement('div'); bar.className = 'strat-switch'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', '选择策略');
    const lab = document.createElement('span'); lab.textContent = '查看策略：'; bar.append(lab);
    for (const id of ids) {
      const b = document.createElement('button'); b.type = 'button'; b.dataset.s = id; b.textContent = NAMES[id] || id;
      b.addEventListener('click', () => { set(id); apply(id); });
      bar.append(b);
    }
    const art = document.querySelector('article[role="main"]') || document.querySelector('article') || document.body;
    const h1 = art.querySelector('h1');
    if (h1) h1.after(bar); else art.prepend(bar);
    const v = get(); apply(ids.includes(v) ? v : ids[0]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
