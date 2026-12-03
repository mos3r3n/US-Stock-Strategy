// Run in the built-in browser on a page at https://query1.finance.yahoo.com
// SYMS and DAYS are replaced before running. Returns a summary; saves
// window._upd (gzip Blob) and triggers a download named us_prices_update.json.gz when DOWNLOAD=true.
const SYMS = __SYMS__, DAYS = __DAYS__, DOWNLOAD = __DOWNLOAD__;
const p2 = Math.floor(Date.now()/1000), p1 = p2 - DAYS*86400;
const data = {}, errs = [];
for (let i=0;i<SYMS.length;i+=8) {
  await Promise.all(SYMS.slice(i,i+8).map(async s => {
    try {
      const r = await fetch(`/v8/finance/chart/${encodeURIComponent(s)}?period1=${p1}&period2=${p2}&interval=1d&events=div,splits`);
      const x = (await r.json()).chart.result[0]; const q = x.indicators.quote[0];
      const rd = a => a.map(v => v==null?null:Math.round(v*10000)/10000);
      data[s] = {t:x.timestamp,o:rd(q.open),h:rd(q.high),l:rd(q.low),c:rd(q.close),v:q.volume,
                 a:rd(x.indicators.adjclose?x.indicators.adjclose[0].adjclose:q.close)};
    } catch(e) { errs.push(s) }
  }));
}
// next earnings dates for the representative stocks (informational)
const REPS = __REPS__; const earnings = {};
try {
  const crumb = await (await fetch('/v1/test/getcrumb',{credentials:'include'})).text();
  for (const s of REPS) {
    try { const j = await (await fetch(`/v10/finance/quoteSummary/${s}?modules=calendarEvents&crumb=${crumb}`,{credentials:'include'})).json();
          const e = j.quoteSummary.result?.[0]?.calendarEvents?.earnings; earnings[s] = (e?.earningsDate||[]).map(d=>d.fmt).join('/'); } catch(e) {}
  }
} catch(e) {}
const txt = JSON.stringify({fetched:new Date().toISOString(), data, earnings});
const blob = await new Response(new Blob([txt]).stream().pipeThrough(new CompressionStream('gzip'))).blob();
window._upd = blob;
if (DOWNLOAD) { const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download='us_prices_update.json.gz'; document.body.appendChild(a); a.click(); }
({n:Object.keys(data).length, errs, bytes:blob.size, last: data.SPY ? new Date(data.SPY.t.at(-1)*1000).toISOString().slice(0,10) : null})
