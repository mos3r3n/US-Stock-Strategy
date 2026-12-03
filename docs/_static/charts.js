/* Interactive return chart: pick a period, the strategies and the view (cumulative return / drawdown, log scale);
   the table below is recomputed for the selected range.
   Usage (raw HTML in Markdown): <div class="ts-chart" data-default="v3,v4,SPY"></div>
   Data comes from docs/_ext/curves.py; the build copies d3 to _static/gen/d3.min.js. */
(function () {
  // UI text follows the page language (<html lang>): Chinese by default, English on the English site
  const EN_UI = (document.documentElement.lang || '').toLowerCase().startsWith('en');
  const I18N = {"从 2015 年起用 9 万美元一直模拟下来，再截取所选区间": "simulate from 2015 with USD 90k, then cut to the range", "从 v3 模拟盘起点重新用 9 万美元模拟，与模拟盘一致": "restart with USD 90k at the v3 paper start, as the paper portfolio", "v3 封存期": "v3 sealed", "v4 前向": "v4 forward", "β（对 QQQ）": "Beta (QQQ)", "今年": "YTD", "从": "from", "全部": "All", "冻结日": "freeze", "到": "to", "区间收益": "Return", "回撤": "Drawdown", "图表需要 d3（构建时复制到 _static/gen/d3.min.js）。": "The chart needs d3 (copied to _static/gen/d3.min.js at build time).", "夏普（扣无风险）": "Sharpe (excess)", "对数坐标": "Log scale", "年化": "CAGR", "年化波动": "Volatility", "开始日期": "Start date", "所选区间数据不足。": "Not enough data in the selected range.", "无": "none", "时间段": "Period", "显示": "View", "最大回撤": "Max drawdown", "模拟起点": "Simulation start", "没有找到曲线数据：请用 python3 tools/build_docs.py 重新构建。": "No chart data: rebuild with python3 tools/build_docs.py.", "策略": "Strategy", "累计收益": "Cumulative return", "结束日期": "End date", "训练期": "Training", "请至少选一个策略。": "Select at least one strategy.", "近1年": "1Y", "近3年": "3Y", "近6个月": "6M", " 标“研究”的方案没有启用。": " Lines marked \"research\" are not in use.", "、": ", ", "：": ": "};
  const T = (s) => (EN_UI && I18N[s] != null ? I18N[s] : s);
  const BASE = (document.currentScript && document.currentScript.src || '').replace(/[^/]*$/, '');
  const pct = (v, s = true) => (v == null || !isFinite(v) ? '—' : (s && v > 0 ? '+' : '') + (v * 100).toFixed(1) + '%');
  const el = (tag, attrs = {}, text) => { const e = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v); if (text != null) e.textContent = text; return e; };
  const iso = (d) => d.toISOString().slice(0, 10);

  // Range metrics: vals = equity, rf = daily risk-free returns, q = QQQ equity over the same days (for beta)
  function stats(vals, rf, q) {
    if (vals.length < 2) return null;
    const r = [], ex = [], qx = [];
    for (let i = 1; i < vals.length; i++) { const ri = vals[i] / vals[i - 1] - 1, f = rf ? rf[i] : 0; r.push(ri); ex.push(ri - f); if (q) qx.push(q[i] / q[i - 1] - 1 - f); }
    const mean = (a) => a.reduce((x, y) => x + y, 0) / a.length, sd = (a) => { const m = mean(a); return Math.sqrt(a.reduce((x, y) => x + (y - m) ** 2, 0) / (a.length - 1)); };
    let peak = vals[0], mdd = 0; for (const v of vals) { peak = Math.max(peak, v); mdd = Math.min(mdd, v / peak - 1); }
    const tot = vals[vals.length - 1] / vals[0] - 1, yrs = r.length / 252, cagr = Math.pow(1 + tot, 1 / yrs) - 1;
    let beta = null; if (q) { const mx = mean(qx), my = mean(ex); let c = 0, v = 0; for (let i = 0; i < qx.length; i++) { c += (qx[i] - mx) * (ex[i] - my); v += (qx[i] - mx) ** 2; } beta = v > 0 ? c / v : null; }
    return { tot, cagr, vol: sd(r) * Math.sqrt(252), mdd, sharpe: sd(ex) > 0 ? mean(ex) / sd(ex) * Math.sqrt(252) : null, calmar: mdd < 0 ? cagr / -mdd : null, beta };
  }

  function mount(root, D) {
    const BASES = D.bases, PS = (D.marks || {}).paper_start;
    const dts = {}; for (const [k, b] of Object.entries(BASES)) dts[k] = b.dates.map((s) => new Date(s + 'T00:00:00Z'));
    const F = BASES.full, first = F.dates[0], last = F.dates[F.dates.length - 1];
    const back = (days) => iso(new Date(Date.parse(last + 'T00:00:00Z') - days * 864e5));
    const M = D.marks || {};
    const PERIODS = [
      ['all', T('全部'), first, last], ['train', T('训练期'), first, M.cutoff], ['sealed', T('v3 封存期'), M.paper_start, last],
      ['v4', T('v4 前向'), M.v4_start, last], ['ytd', T('今年'), last.slice(0, 4) + '-01-01', last], ['y3', T('近3年'), back(365 * 3), last],
      ['y1', T('近1年'), back(365), last], ['m6', T('近6个月'), back(182), last]];
    const st = { period: root.dataset.period || 'all', a: first, b: last, basis: 'full', on: new Set((root.dataset.default || D.default.join(',')).split(',')), mode: 'ret', log: false };
    const autoBasis = () => { st.basis = BASES.paper && PS && st.a >= PS ? 'paper' : 'full'; };
    { const p0 = PERIODS.find((x) => x[0] === st.period && x[2] && x[2] <= last); if (p0) { st.a = p0[2]; st.b = p0[3]; } else st.period = 'all'; autoBasis(); }

    // ---------- controls ----------
    const ctl = el('div', { class: 'ts-ctl' });
    const prow = el('div', { class: 'ts-row', role: 'group', 'aria-label': T('时间段') });
    prow.append(el('span', { class: 'ts-lab' }, T('时间段')));
    const pbtn = {};
    for (const [k, lab, a] of PERIODS) {
      const b = el('button', { type: 'button', class: 'ts-seg' }, lab); pbtn[k] = b;
      const ok = a && a <= last; if (!ok) { b.disabled = true; b.title = a ? (EN_UI ? `from ${a}, no data yet` : `从 ${a} 起算，尚无数据`) : T('无'); }
      b.addEventListener('click', () => { st.period = k; const p = PERIODS.find((x) => x[0] === k); st.a = p[2]; st.b = p[3]; autoBasis(); draw(); }); prow.append(b);
    }
    const fa = el('input', { type: 'date', min: first, max: last, 'aria-label': T('开始日期') }), fb = el('input', { type: 'date', min: first, max: last, 'aria-label': T('结束日期') });
    const setCustom = () => { if (fa.value && fb.value && fa.value < fb.value) { st.period = 'custom'; st.a = fa.value; st.b = fb.value; autoBasis(); draw(); } };
    fa.addEventListener('change', setCustom); fb.addEventListener('change', setCustom);
    prow.append(el('span', { class: 'ts-lab ts-gap' }, T('从')), fa, el('span', { class: 'ts-lab' }, T('到')), fb);

    const srow = el('div', { class: 'ts-row', role: 'group', 'aria-label': T('策略') });
    srow.append(el('span', { class: 'ts-lab' }, T('策略')));
    for (const k of D.order) {
      const lab = el('label', { class: 'ts-chip' }); const cb = el('input', { type: 'checkbox' }); cb.checked = st.on.has(k);
      cb.addEventListener('change', () => { cb.checked ? st.on.add(k) : st.on.delete(k); draw(); });
      const sw = el('i', { class: 'ts-sw' }); sw.style.background = D.colors[k];
      lab.append(cb, sw, document.createTextNode(D.labels[k])); srow.append(lab);
    }

    const brow = el('div', { class: 'ts-row', role: 'group', 'aria-label': T('模拟起点') });
    brow.append(el('span', { class: 'ts-lab' }, T('模拟起点')));
    const bbtn = {};
    for (const [k, lab, tip] of [['full', (EN_UI ? `continuous from ${first}` : `${first} 起连续模拟`), T('从 2015 年起用 9 万美元一直模拟下来，再截取所选区间')],
                                ['paper', (EN_UI ? `fresh start ${PS} (as the paper portfolio)` : `${PS} 起重新开始（同模拟盘）`), T('从 v3 模拟盘起点重新用 9 万美元模拟，与模拟盘一致')]]) {
      if (!BASES[k]) continue;
      const b = el('button', { type: 'button', class: 'ts-seg', title: tip }, lab); bbtn[k] = b;
      b.addEventListener('click', () => {
        st.basis = k;
        if (k === 'paper' && st.a < PS) { st.period = PERIODS.find((x) => x[0] === 'sealed') ? 'sealed' : 'custom'; st.a = PS; st.b = last; }
        draw();
      });
      brow.append(b);
    }
    const vrow = el('div', { class: 'ts-row', role: 'group', 'aria-label': T('显示') });
    vrow.append(el('span', { class: 'ts-lab' }, T('显示')));
    const vbtn = {};
    for (const [k, lab] of [['ret', T('累计收益')], ['dd', T('回撤')]]) { const b = el('button', { type: 'button', class: 'ts-seg' }, lab); vbtn[k] = b; b.addEventListener('click', () => { st.mode = k; draw(); }); vrow.append(b); }
    const logl = el('label', { class: 'ts-chip' }); const logc = el('input', { type: 'checkbox' }); logl.append(logc, document.createTextNode(T('对数坐标')));
    logc.addEventListener('change', () => { st.log = logc.checked; draw(); }); vrow.append(logl);
    ctl.append(prow, brow, srow, vrow);

    const box = el('div', { class: 'ts-box' }); const tip = el('div', { class: 'ts-tip' }); tip.hidden = true;
    const note = el('p', { class: 'ts-note' });
    const tbl = el('table', { class: 'ts-table' });
    root.replaceChildren(ctl, box, note, el('div', { class: 'ts-tablewrap' }, null)); root.lastChild.append(tbl);

    function range(B) {
      let i0 = B.dates.findIndex((d) => d >= st.a); if (i0 < 0) i0 = 0;
      let i1 = B.dates.length - 1; while (i1 > 0 && B.dates[i1] > st.b) i1--;
      return [i0, i1];
    }

    function draw() {
      for (const [k, b] of Object.entries(pbtn)) b.setAttribute('aria-pressed', String(st.period === k));
      for (const [k, b] of Object.entries(vbtn)) b.setAttribute('aria-pressed', String(st.mode === k));
      for (const [k, b] of Object.entries(bbtn)) b.setAttribute('aria-pressed', String(st.basis === k));
      const B = BASES[st.basis], dates = dts[st.basis];
      logc.disabled = st.mode !== 'ret'; logl.classList.toggle('ts-off', st.mode !== 'ret');
      const [i0, i1] = range(B);
      if (document.activeElement !== fa) fa.value = B.dates[i0]; if (document.activeElement !== fb) fb.value = B.dates[i1];
      box.replaceChildren(); tip.hidden = true; box.append(tip);
      const keys = D.order.filter((k) => st.on.has(k));
      note.textContent = (EN_UI ? `${B.dates[i0]} to ${B.dates[i1]}; curves restart at 0% on the first day of the range. ` : `${B.dates[i0]} 至 ${B.dates[i1]}，曲线以区间第一天为 0% 重新起算。`) + (st.basis === 'paper'
        ? (EN_UI ? `Every strategy is simulated afresh from ${B.start} with USD 90k (as the paper portfolio).` : `每个策略都从 ${B.start} 起重新用 9 万美元模拟（与模拟盘一致）。`) : (EN_UI ? `Every strategy is simulated continuously from ${B.start} with USD 90k, then cut to the selected range; for post-freeze results choose "fresh start ${PS}".` : `每个策略都从 ${B.start} 起用 9 万美元连续模拟，再截取所选区间；看冻结后的表现请选“${PS} 起重新开始”。`))
        + (D.research.some((k) => st.on.has(k)) ? T(' 标“研究”的方案没有启用。') : '');
      if (i1 - i0 < 2 || !keys.length) { box.append(el('p', { class: 'ts-note' }, keys.length ? T('所选区间数据不足。') : T('请至少选一个策略。'))); tbl.replaceChildren(); return; }
      const idx = d3.range(i0, i1 + 1);
      const val = {}; for (const k of keys) {
        const s = B.series[k], b0 = i0 === 0 ? 1 : s[i0];   // from the simulation start, measure against the capital (=1), as the paper portfolio does
        if (st.mode === 'ret') val[k] = idx.map((i) => s[i] / b0 - 1);
        else { let pk = -Infinity; val[k] = idx.map((i) => { pk = Math.max(pk, s[i]); return s[i] / pk - 1; }); }
      }
      const W = Math.max(320, box.clientWidth || 700), H = Math.round(Math.min(420, Math.max(260, W * 0.42))), m = { t: 12, r: 118, b: 26, l: 54 };
      const x = d3.scaleUtc([dates[i0], dates[i1]], [m.l, W - m.r]);
      const all = keys.flatMap((k) => val[k]); let y;
      const useLog = st.mode === 'ret' && st.log;
      if (useLog) y = d3.scaleLog([Math.min(1, d3.min(all) + 1) * 0.97, Math.max(1, d3.max(all) + 1) * 1.03], [H - m.b, m.t]);
      else y = d3.scaleLinear([Math.min(0, d3.min(all)), Math.max(0, d3.max(all))], [H - m.b, m.t]).nice();
      const Y = (v) => y(useLog ? v + 1 : v);
      const svg = d3.select(box).append('svg').attr('viewBox', `0 0 ${W} ${H}`).attr('width', '100%').attr('role', 'img')
        .attr('aria-label', (st.mode === 'ret' ? T('累计收益') : T('回撤')) + T('：') + keys.map((k) => D.labels[k]).join(T('、')));
      const span = (dates[i1] - dates[i0]) / 864e5;
      svg.append('g').attr('class', 'ts-axis').attr('transform', `translate(0,${H - m.b})`)
        .call(d3.axisBottom(x).ticks(Math.max(3, Math.floor(W / 110))).tickFormat(d3.utcFormat(span > 500 ? '%Y' : span > 120 ? '%Y-%m' : '%m-%d')).tickSizeOuter(0));
      const fmtY = (v) => { const r = useLog ? v - 1 : v; return (r > 0 ? '+' : '') + (r * 100).toFixed(0) + '%'; };
      svg.append('g').attr('class', 'ts-axis ts-grid').attr('transform', `translate(${m.l},0)`)
        .call((useLog ? d3.axisLeft(y).tickValues([-0.5, -0.3, -0.2, -0.1, 0, 0.25, 0.5, 1, 2, 3, 5, 8, 12, 20].map((r) => r + 1).filter((v) => v >= y.domain()[0] && v <= y.domain()[1]))
          : d3.axisLeft(y).ticks(5)).tickSize(-(W - m.l - m.r)).tickFormat(fmtY)).call((g) => g.select('.domain').remove());
      if (!useLog || (y.domain()[0] <= 1 && y.domain()[1] >= 1)) svg.append('line').attr('class', 'ts-zero').attr('x1', m.l).attr('x2', W - m.r).attr('y1', Y(0)).attr('y2', Y(0));
      for (const [d, lab] of [[M.cutoff, T('冻结日')], [M.paper_start === M.cutoff ? null : null, ''], [M.v4_start, T('v4 前向')]]) {
        if (!d) continue; const t = new Date(d + 'T00:00:00Z'); if (t <= dates[i0] || t > dates[i1]) continue;
        svg.append('line').attr('class', 'ts-mark').attr('x1', x(t)).attr('x2', x(t)).attr('y1', m.t).attr('y2', H - m.b);
        svg.append('text').attr('class', 'ts-marklab').attr('x', x(t) + 4).attr('y', m.t + 10).text(lab);
      }
      const line = d3.line().x((_, j) => x(dates[idx[j]])).y((v) => Y(v));
      const ends = [];
      for (const k of keys) {
        const bench = k === 'SPY' || k === 'QQQ' || k === 'B70';
        svg.append('path').datum(val[k]).attr('fill', 'none').attr('stroke', D.colors[k]).attr('stroke-width', bench ? 1.3 : 1.8)
          .attr('stroke-dasharray', bench ? '4 3' : null).attr('d', line);
        const v = val[k][val[k].length - 1]; ends.push({ y: Y(v), t: `${k} ${pct(v)}`, c: D.colors[k] });
      }
      ends.sort((p, q) => p.y - q.y); for (let i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
      for (const e of ends) svg.append('text').attr('class', 'ts-end').attr('x', W - m.r + 6).attr('y', e.y).attr('dy', '0.32em').attr('fill', e.c).text(e.t);
      const vl = svg.append('line').attr('class', 'ts-hover').attr('y1', m.t).attr('y2', H - m.b).style('display', 'none');
      const xs = idx.map((i) => dates[i]); const bis = d3.bisector((d) => d).center;
      svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', W - m.l - m.r).attr('height', H - m.t - m.b).attr('fill', 'transparent')
        .on('pointermove', (ev) => {
          const [mx] = d3.pointer(ev); const j = bis(xs, x.invert(mx)); const t = xs[j];
          vl.attr('x1', x(t)).attr('x2', x(t)).style('display', null);
          tip.replaceChildren(el('div', { class: 'ts-tipd' }, iso(t)), ...keys.map((k) => { const r = el('div'); const s = el('i', { class: 'ts-sw' }); s.style.background = D.colors[k]; r.append(s, document.createTextNode(`${k} ${pct(val[k][j])}`)); return r; }));
          tip.hidden = false; const sx = box.clientWidth / W; const left = x(t) * sx + 12;
          tip.style.left = Math.min(box.clientWidth - tip.offsetWidth - 4, left) + 'px'; tip.style.top = '6px';
        })
        .on('pointerleave', () => { tip.hidden = true; vl.style('display', 'none'); });

      // stats table for the selected window
      tbl.replaceChildren();
      const th = el('tr'); for (const h of [T('策略'), T('区间收益'), T('年化'), T('年化波动'), T('最大回撤'), T('夏普（扣无风险）'), 'Calmar', T('β（对 QQQ）')]) th.append(el('th', {}, h));
      const thead = el('thead'); thead.append(th); const tb = el('tbody');
      for (const k of keys) {
        const pre = i0 === 0 ? [1] : [], sl = (a) => pre.concat(a.slice(i0, i1 + 1));
        const s = stats(sl(B.series[k]), B.rf ? (i0 === 0 ? [0] : []).concat(B.rf.slice(i0, i1 + 1)) : null, sl(B.series.QQQ)); const tr = el('tr');
        const c0 = el('td', { class: 'l' }); const sw = el('i', { class: 'ts-sw' }); sw.style.background = D.colors[k]; c0.append(sw, document.createTextNode(D.labels[k])); tr.append(c0);
        for (const [v, cls] of [[pct(s && s.tot), s && s.tot], [pct(s && s.cagr), s && s.cagr], [pct(s && s.vol, false)], [pct(s && s.mdd, false)], [s && s.sharpe != null ? s.sharpe.toFixed(2) : '—'], [s && s.calmar != null ? s.calmar.toFixed(2) : '—'], [s && s.beta != null ? s.beta.toFixed(2) : '—']]) {
          const td = el('td', {}, v); if (cls != null) td.classList.add(cls > 0 ? 'up' : cls < 0 ? 'dn' : 'z'); tr.append(td);
        }
        tb.append(tr);
      }
      tbl.append(thead, tb);
    }
    draw();
    let t; window.addEventListener('resize', () => { clearTimeout(t); t = setTimeout(draw, 150); });
  }

  function init() {
    document.querySelectorAll('.ts-chart').forEach((root) => {
      if (typeof d3 === 'undefined') { root.textContent = T('图表需要 d3（构建时复制到 _static/gen/d3.min.js）。'); return; }
      const D = window.__CURVES__;   // data inlined at build time (works offline with file://)
      if (D) return mount(root, D);
      fetch(BASE + (root.dataset.src || 'gen/curves.json')).then((r) => r.json()).then((d) => mount(root, d))
        .catch(() => { root.textContent = T('没有找到曲线数据：请用 python3 tools/build_docs.py 重新构建。'); });
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
