// Macro reference data (display only; never used by the strategy). Run in the built-in browser:
//   on a page at https://fred.stlouisfed.org            -> downloads macro_fred.json (series + CPI/jobs/PCE release dates)
//   on https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm -> downloads macro_cal.json (FOMC meetings)
// The DOWNLOAD placeholder below is replaced with true/false before running. Returns a short summary.
const DOWNLOAD = __DOWNLOAD__;
const save = (name, obj) => {
  const txt = JSON.stringify(obj); window._macro = txt;
  if (DOWNLOAD) { const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([txt], { type: 'application/json' })); a.download = name; document.body.appendChild(a); a.click(); }
  return txt.length;
};
const now = new Date(), Y = now.getUTCFullYear();
if (location.hostname.endsWith('stlouisfed.org')) {
  // id, frequency (omit = native), aggregation, start
  const SER = [
    ['DFEDTARU', null, null, '2015-01-01', 'changes'], ['DFEDTARL', null, null, '2015-01-01', 'changes'],
    ['EFFR', 'Monthly', 'avg', '2015-01-01'], ['DGS2', 'Monthly', 'avg', '2015-01-01'], ['DGS10', 'Monthly', 'avg', '2015-01-01'],
    ['DGS2', null, null, `${Y}-01-01`, 'last', 'DGS2_d'], ['DGS10', null, null, `${Y}-01-01`, 'last', 'DGS10_d'],
    ['CPIAUCSL'], ['CPILFESL'], ['PCEPI'], ['PCEPILFE'], ['UNRATE'], ['PAYEMS'], ['ICSA', null, null, `${Y - 1}-01-01`],
  ];
  const series = {}, errs = [];
  for (const [id, fq, fam, cosd = '2014-01-01', keep, as] of SER) {
    try {
      let u = `/graph/fredgraph.csv?id=${id}&cosd=${cosd}`; if (fq) u += `&fq=${fq}&fam=${fam}`;
      const L = (await (await fetch(u)).text()).trim().split('\n');
      if (!/^observation_date,/.test(L[0])) throw new Error('bad csv');
      let rows = L.slice(1).map((l) => l.split(',')).filter((r) => r[1] !== '' && r[1] !== '.').map((r) => [r[0], Number(r[1])]);
      if (keep === 'changes') rows = rows.filter((r, i) => i === 0 || r[1] !== rows[i - 1][1] || i === rows.length - 1);
      if (keep === 'last') rows = rows.slice(-5);
      series[as || id] = rows;
    } catch (e) { errs.push(id) }
  }
  // release dates (FRED calendar pages; times shown there are US Central)
  const REL = { cpi: 10, jobs: 50, pce: 54 }, releases = {};
  const MON = { January: 1, February: 2, March: 3, April: 4, May: 5, June: 6, July: 7, August: 8, September: 9, October: 10, November: 11, December: 12 };
  for (const [k, rid] of Object.entries(REL)) {
    releases[k] = [];
    for (const y of [Y, Y + 1]) {
      try {
        const d = new DOMParser().parseFromString(await (await fetch(`/releases/calendar?rid=${rid}&y=${y}`)).text(), 'text/html');
        for (const tr of d.querySelectorAll('table tr')) {
          const m = tr.textContent.replace(/\s+/g, ' ').trim().match(/^\w+day (\w+) (\d{1,2}), (\d{4})/);
          if (m && MON[m[1]]) releases[k].push(`${m[3]}-${String(MON[m[1]]).padStart(2, '0')}-${m[2].padStart(2, '0')}`);
        }
      } catch (e) { errs.push(k + y) }
    }
    releases[k] = [...new Set(releases[k])].sort();
  }
  const bytes = save('macro_fred.json', { fetched: now.toISOString(), source: 'FRED (St. Louis Fed)', series, releases });
  ({ file: 'macro_fred.json', n: Object.keys(series).length, errs, bytes, last: Object.fromEntries(Object.entries(series).map(([k, v]) => [k, v.at(-1)])), next: Object.fromEntries(Object.entries(releases).map(([k, v]) => [k, v.find((d) => d >= now.toISOString().slice(0, 10))])) })
} else if (location.hostname.endsWith('federalreserve.gov')) {
  // month cells look like "March" or "Jan/Feb"; date cells like "17-18*", "31-1", "22 (notation vote)"
  const M3 = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
  const fomc = [];
  document.querySelectorAll('.panel').forEach((p) => {
    const y = (p.querySelector('.panel-heading')?.textContent.match(/(20\d\d) FOMC Meetings/) || [])[1]; if (!y) return;
    p.querySelectorAll('.fomc-meeting').forEach((m) => {
      const ms = (m.querySelector('.fomc-meeting__month')?.textContent.trim() || '').split('/').map((s) => M3[s.trim().slice(0, 3).toLowerCase()]);
      const dd = m.querySelector('.fomc-meeting__date')?.textContent.trim() || '';
      const days = dd.match(/\d+/g); if (!ms[0] || !days || /notation|unscheduled|conference call/i.test(dd)) return;
      const d2 = (mo, d) => `${y}-${String(mo).padStart(2, '0')}-${d.padStart(2, '0')}`;
      // the decision is announced on the last day; "31-1" ends in the next month
      const endMon = ms[1] || (days.length > 1 && Number(days.at(-1)) < Number(days[0]) ? ms[0] + 1 : ms[0]);
      fomc.push({ start: d2(ms[0], days[0]), end: d2(endMon, days.at(-1)), sep: dd.includes('*') });
    });
  });
  fomc.sort((a, b) => a.end.localeCompare(b.end));
  const bytes = save('macro_cal.json', { fetched: now.toISOString(), source: 'federalreserve.gov FOMC calendar', fomc });
  ({ file: 'macro_cal.json', n: fomc.length, bytes, next: fomc.find((m) => m.end >= now.toISOString().slice(0, 10)) })
} else { ({ error: 'open fred.stlouisfed.org or federalreserve.gov first' }) }
