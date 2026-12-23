const $ = selector => document.querySelector(selector);
const paths = {
  overview: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  acquisition: 'M3 18l7-7 4 4 7-9m-7 0h7v7',
  retention: 'M3 21v-2a6 6 0 0 1 6-6h2a6 6 0 0 1 6 6v2 M6 7a4 4 0 1 0 8 0 4 4 0 1 0-8 0 M17 4q6 3 0 7m1 3q4 1 4 7',
  planner: 'M3 7h4m4 0h10M3 17h10m4 0h4M7 4h4v6H7zM13 14h4v6h-4z',
  calendar: 'M4 5h16v16H4zM4 10h16M8 3v4m8-4v4',
  down: 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  book: 'M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15',
  code: 'M7 7l-5 5 5 5m10-10 5 5-5 5M14 4l-4 16',
  idea: 'M8 17c0-4-3-4-3-8a7 7 0 0 1 14 0c0 4-3 4-3 8zM10 21h4'
};
const icon = id => `<svg aria-hidden="true" class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[id]}"/></svg>`;
const pages = {
  overview: 'Revenue overview',
  acquisition: 'Acquisition',
  retention: 'Retention',
  planner: 'Scenario planner'
};
$('nav').innerHTML = Object.keys(pages).map(k => `<a href="#${k}">${icon(k)}${k[0].toUpperCase()+k.slice(1)}</a>`).join('');
document.querySelectorAll('[data-icon]').forEach(el => el.insertAdjacentHTML('afterbegin', icon(el.dataset.icon)));
document.addEventListener('click', e => {
  if (!e.target.closest('summary')) $('details').open = false
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') $('details').open = false
});

const months = DATA.monthly,
  period = $('#period');
const fmt = n => Math.round(n).toLocaleString('en-US');
const usd = n => (n < 0 ? '−' : '') + '$' + fmt(Math.abs(n));
const compact = n => n < 0 ? '−' + compact(-n) : n >= 1e6 ? '$' + (n / 1e6).toFixed(2) + 'M' : usd(n);
const pct = (n, d = 1) => n == null ? '—' : (n * 100).toFixed(d) + '%';
const signed = (n, format) => (n > 0 ? '+' : '') + format(n);
const label = (month, short = false) => new Date(month + 'T12:00:00').toLocaleDateString('en-US', {
  month: 'short',
  year: short ? '2-digit' : 'numeric'
});
const sum = (a, k) => a.reduce((s, r) => s + r[k], 0);
const colors = ['#6049ec', '#109f89', '#e7a033', '#e76177'];
const dot = (name, color) => `<span><i class="dot" style="--color:${color}"></i>${name}</span>`;
const head = (title, sub = '', extra = '') => `<div class="head"><div><h2>${title}</h2>${sub?`<p>${sub}</p>`:''}</div>${extra}</div>`;
const notice = (title, body, href, action) => `<section class="notice">${icon('idea')}<div><h2>${title}</h2><p>${body}</p></div><a href="${href}">${action} →</a></section>`;
const table = (cols, rows, cls = '') => `<div class="scroll"><table class="${cls}"><thead><tr>${cols.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(x=>`<td>${x}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
const bar = (name, value, width, color) => `<div><div class="row"><span>${name}</span><b>${value}</b></div><div class="track"><i style="--color:${color};--width:${width*100}%"></i></div></div>`;
let current, previous, historyRows, channels, page, range = 12,
  chart;
period.innerHTML = months.map((r, i) => i >= 2 ? `<option value="${i}">${label(r.month)}</option>` : '').reverse().join('');
period.onchange = render;

function stat(name, key, format = fmt, inverse = false, points = false) {
  const series = historyRows.slice(-12).map(r => r[key]).filter(x => x != null);
  const value = current[key],
    last = previous[key];
  const delta = points ? value - last : last ? value / last - 1 : null;
  const good = inverse ? delta <= 0 : delta >= 0;
  const low = Math.min(...series),
    span = Math.max(...series) - low || 1;
  const line = series.map((v, i) => [i * 78 / (series.length - 1), 28 - 24 * (v - low) / span].join(',')).join(' ');
  return `<section class="card stat"><div class="name">${name}</div><div class="value" title="${format(value)}">${format(value)}</div>
    <div class="row"><span class="chip ${good?'up':'down'}">${delta==null?'—':(delta>=0?'↗ ':'↘ ')+(points?(Math.abs(delta)*100).toFixed(2)+' pp':pct(Math.abs(delta)))}</span> vs prior
    <svg class="spark" aria-hidden="true" viewBox="0 0 80 32" preserveAspectRatio="none"><polyline points="${line}" fill="none" stroke="${good?colors[1]:colors[3]}" stroke-width="2" stroke-linejoin="round"/></svg></div></section>`;
}

// Use measured pixel coordinates so axis text stays legible at every width.
function draw() {
  const el = $('.plot');
  if (!el || !chart) return;
  const {
    labels,
    lines
  } = chart, w = el.clientWidth, h = w < 390 ? 206 : 240;
  const max = Math.max(...lines.flatMap(l => l.values));
  const step = 10 ** Math.floor(Math.log10(max / 4));
  const top = Math.ceil(max / (4 * step)) * 4 * step;
  const dx = (w - 76) / (labels.length - 1),
    x = i => 49 + i * dx,
    y = v => h - 31 - (h - 46) * v / top;
  const axis = (x, y, t, anchor = 'middle') => `<text x="${x}" y="${y}" fill="#6a768b" text-anchor="${anchor}" font-size="11">${t}</text>`;
  let svg = `<defs><linearGradient id="fade" x2="0" y2="1"><stop stop-color="#654df0" stop-opacity=".2"/><stop offset="1" stop-color="#654df0" stop-opacity=".01"/></linearGradient></defs>`;
  for (let i = 0; i <= 4; i++) {
    const v = top * i / 4;
    svg += `<path d="M49 ${y(v)}H${w-14}" stroke="#e4e7f0" stroke-dasharray="4 4"/>` + axis(40, y(v) + 4, v >= 1e6 ? '$' + +(v / 1e6).toFixed(2) + 'M' : v ? '$' + v / 1000 + 'k' : '$0', 'end');
  }
  const skip = Math.ceil(47 / dx);
  labels.forEach((l, i) => {
    if (i === labels.length - 1 || (i % skip === 0 && labels.length - 1 - i >= skip)) svg += axis(x(i), h - 6, l)
  });
  for (const [i, line] of lines.entries()) {
    const d = line.values.map((v, j) => `${j?'L':'M'}${x(j)} ${y(v)}`).join('');
    if (!i) svg += `<path d="${d}V${y(0)}H49Z" fill="url(#fade)"/>`;
    svg += `<path d="${d}" fill="none" stroke="${line.color}" stroke-width="3" stroke-linejoin="round" stroke-dasharray="${i?'6 5':'none'}"/>`;
    svg += line.values.map((v, j) => `<circle cx="${x(j)}" cy="${y(v)}" r="${j===labels.length-1?5:3}" stroke="white" stroke-width="1.6" fill="${line.color}"/>`).join('');
  }
  el.innerHTML = `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${lines.map(l=>l.name+' '+usd(l.values[0])+' to '+usd(l.values.at(-1))).join(', ')}">${svg}</svg><div class="tip" hidden></div>`;
  const tip = el.lastElementChild;
  el.onpointermove = e => {
    const i = Math.max(0, Math.min(labels.length - 1, Math.round((e.clientX - el.getBoundingClientRect().left - 49) / dx)));
    tip.innerHTML = `<strong>${labels[i]}</strong>` + lines.map(l => `<div>${l.name} · ${usd(l.values[i])}</div>`).join('');
    tip.hidden = false;
    tip.style.left = Math.min(w - tip.offsetWidth, Math.max(0, x(i) - tip.offsetWidth / 2)) + 'px';
  };
  el.onpointerleave = () => tip.hidden = true;
}
window.addEventListener('resize', draw);

function overview() {
  const m = current,
    rows = historyRows.slice(-range);
  chart = {
    labels: rows.map(r => range === 24 ? label(r.month, true) : label(r.month).slice(0, 3)),
    lines: [{
      name: 'MRR',
      color: colors[0],
      values: rows.map(r => r.mrr)
    }]
  };
  const changes = [
    ['New business', m.added],
    ['Expansion', m.expansion],
    ['Contraction', -m.contraction],
    ['Churn', -m.cancelled]
  ];
  const toggle = `<div class="toggle">${[6,12,24].map(n=>`<button aria-pressed="${n===range}" onclick="range=${n};render()">${n}M</button>`).join('')}</div>`;
  const gap = m.net - m.added;
  return `<div class="stats">${stat('Monthly recurring revenue','mrr',usd)}${stat('Annual run rate','arr',compact)}${stat('Active customers','customers')}${stat('Customer churn','churn',v=>pct(v,2),true,true)}</div>
  <div class="split"><section class="card">${head('Revenue growth','Monthly recurring revenue',toggle)}
  <div class="key">${dot('MRR',colors[0])}<span>${label(rows[0].month)} – ${label(m.month)}</span></div><div class="plot"></div></section>
  <section class="card">${head('MRR movements','Change from '+label(previous.month))}
  <div class="flow">${changes.map(([n,v],i)=>bar(n,signed(v,usd),Math.abs(v)/Math.max(...changes.map(c=>Math.abs(c[1]))),colors[i])).join('')}</div>
  <div class="row total">Net new MRR <b class="${m.net>=0?'up':'down'}">${signed(m.net,usd)}</b></div></section></div>
  ${notice(gap<0?'New sales are covering a retention gap':'Existing customers are adding revenue',`New customers added ${usd(m.added)} in MRR. Existing accounts ${gap<0?'lost':'added'} ${usd(Math.abs(gap))} after upgrades, downgrades and cancellations. Net revenue retention was ${pct(m.nrr)}.`,'#planner','Model a change')}
  <section class="card">${head('Channel performance','Acquisition costs and new recurring revenue','<a class="link" href="#acquisition">Explore acquisition →</a>')}
  ${table(['Channel','Spend','New customers','CAC','New MRR','Payback'],channels.map(r=>[r.channel,usd(r.cost),fmt(r.wins),usd(r.cost/r.wins),usd(r.added),(r.cost/(r.added*.8)).toFixed(1)+' mo']))}</section>`;
}

function acquisition() {
  const m = current,
    ltv = m.mrr / m.customers * .8 / m.churn;
  const funnel = [
    ['Leads', m.leads],
    ['Qualified', m.qualified],
    ['Won', m.wins]
  ];
  const best = channels[0];
  return `<div class="stats">${stat('Leads','leads')}${stat('New customers','wins')}${stat('Acquisition cost','cac',usd,true)}
  <section class="card stat"><div class="name">Est. lifetime value</div><div class="value">${usd(ltv)}</div><small>${(ltv/m.cac).toFixed(1)}× acquisition cost</small></section></div>
  <div class="pair"><section class="card">${head('Sales funnel','Share of all leads in the selected month')}<div class="flow">${funnel.map(([k,n],i)=>bar(k,fmt(n)+' · '+pct(n/m.leads),n/m.leads,colors[i])).join('')}</div></section>
  <section class="card">${head('Cost per customer','Acquisition spend divided by wins')}<div class="flow">${channels.map((r,i)=>bar(r.channel,usd(r.cost/r.wins),r.cost/r.wins/Math.max(...channels.map(c=>c.cost/c.wins)),colors[i])).join('')}</div></section></div>
  ${notice(best.channel+' has the fastest payback',`At an 80% gross margin, new business from ${best.channel} would recover acquisition costs in ${(best.cost/best.added/.8).toFixed(1)} months if customers stay. Test a small budget shift before scaling.`,'#planner','Adjust spend')}
  <section class="card">${head('Channel economics','Annualized contribution assumes 12 months of new revenue at 80% margin, less acquisition cost.')}
  ${table(['Channel','Leads','Qualified','Wins','Win / lead','Spend','New MRR','Annualized contribution'],channels.map(r=>[r.channel,fmt(r.leads),fmt(r.qualified),fmt(r.wins),pct(r.wins/r.leads),usd(r.cost),usd(r.added),usd(r.annualized_contribution)]))}
  <p>Lifetime value uses current revenue per account × 80% ÷ monthly customer churn. This simple estimate assumes constant churn and no expansion.</p></section>`;
}

function retention() {
  const m = current,
    quiet = m.quiet_lost / m.quiet,
    other = (m.lost - m.quiet_lost) / (m.starting - m.quiet);
  const ages = Array.from({
    length: 12
  }, (_, i) => i);
  const rows = historyRows.slice(-12).map(r => {
    const cohort = DATA.cohorts.filter(c => c.cohort === r.month);
    return `<tr><th>${label(r.month)}</th><td>${fmt(r.wins)}</td>${ages.map(a=>{
      const c=cohort[a];
      if(!c||c.age>months.indexOf(m)-months.indexOf(r))return '<td>–</td>';
      const alpha=Math.max(.08,(c.retention-.55)*2);
      return `<td title="${c.retained} retained" style="background:rgba(86,65,213,${alpha});color:${alpha>.63?'white':'#1a2240'}">${pct(c.retention,0)}</td>`;
    }).join('')}</tr>`;
  }).join('');
  return `<div class="stats">${stat('Net revenue retention','nrr',pct,false,true)}${stat('Customer churn','churn',pct,true,true)}${stat('Lost customers','lost',fmt,true)}${stat('Lost MRR','cancelled',usd,true)}</div>
  ${notice('Low activity is a warning sign',`${pct(quiet)} of accounts active fewer than five days last month churned, compared with ${pct(other)} of more active accounts. Test targeted onboarding to see whether it helps.`,'#planner','Model lower churn')}
  <section class="card">${head('Customer retention by cohort','Share of each signup group still paying after each month. A dash marks an unobserved month.')}
  <div class="scroll"><table class="heat"><thead><tr><th>Cohort</th><th>Size</th>${ages.map(a=>`<th>M${a}</th>`).join('')}</tr></thead><tbody>${rows}</tbody></table></div></section>`;
}

function assumptions() {
  const rows = historyRows.slice(-3);
  return {
    churn: sum(rows, 'lost') / sum(rows, 'starting'),
    growth: (sum(rows, 'net') - sum(rows, 'added')) / sum(rows, 'opening'),
    added: sum(rows, 'added') / 3,
    cost: sum(rows, 'cost') / 3
  };
}

function planner() {
  const a = assumptions();
  const slider = (name, title, min, max, start, step = 1) => `<div><div class="row"><strong>${title}</strong><output id="${name}Out"></output></div><input type="range" aria-label="${title}" id="${name}" min="${min}" max="${max}" step="${step}" value="${start}" oninput="forecast()"></div>`;
  return `<div id="results" class="stats"></div><div class="split"><section class="card">${head('12-month revenue forecast','Monthly recurring revenue · '+label(current.month)+' onward')}
  <div class="key">${dot('Scenario',colors[0])}${dot('Baseline','#75819a')}</div><div class="plot"></div></section>
  <section class="card">${head('Assumptions','','<button class="btn" onclick="resetPlan()">Reset</button>')}<div class="controls">
  ${slider('price','Price change',-20,30,5)}${slider('churn','Monthly churn',0,10,a.churn*100,'any')}${slider('spend','Acquisition spend',-50,100,0)}</div>
  <div class="row"><button class="btn" onclick="preset(0,-1)">Cut churn 1 pp</button><button class="btn" onclick="preset(20,0)">Spend 20% more</button></div></section></div>
  <div id="decision" aria-live="polite"></div>
  <section class="card">${head('Forecast detail','Gross margin is fixed at 80%. Contribution is the change in gross profit less incremental spend.','<button class="btn" onclick="downloadPlan()">Download CSV</button>')}
  <div id="schedule"></div><p>Baseline holds the last three months’ average new MRR, spend and weighted existing-account growth constant. New MRR scales with spend. Price changes apply to all accounts immediately. Each percentage point of churn avoided preserves one point of starting MRR each month. No price elasticity, seasonality or retention program costs are modeled.</p></section>`;
}

function preset(spend, delta) {
  $('#price').value = 0;
  $('#churn').value = assumptions().churn * 100 + delta;
  $('#spend').value = spend;
  forecast();
}

function resetPlan() {
  preset(0, 0)
}
let schedule;

function forecast() {
  const a = assumptions();
  const [price, churn, spend] = ['price', 'churn', 'spend'].map(id => {
    const n = Number($('#' + id).value) / 100;
    $('#' + id + 'Out').textContent = pct(n, id === 'churn' ? 2 : 0);
    return n;
  });
  let base = current.mrr,
    alt = current.mrr,
    gain = 0;
  const labels = [label(current.month, true)],
    scenario = [alt],
    baseline = [base];
  schedule = [];
  for (let i = 1; i <= 12; i++) {
    const date = new Date(current.month + 'T12:00:00');
    date.setMonth(date.getMonth() + i);
    const month = date.toLocaleDateString('en-US', {
      month: 'short',
      year: '2-digit'
    });
    base = base * (1 + a.growth) + a.added;
    alt = alt * (i === 1 ? 1 + price : 1) * (1 + a.growth + (a.churn - churn)) + a.added * (1 + spend) * (1 + price);
    const impact = (alt - base) * .8 - a.cost * spend;
    gain += impact;
    labels.push(month);
    scenario.push(alt);
    baseline.push(base);
    schedule.push([month, base, alt, 12 * alt, impact]);
  }
  chart = {
    labels,
    lines: [{
      values: scenario,
      name: 'Scenario',
      color: colors[0]
    }, {
      values: baseline,
      name: 'Baseline',
      color: '#75819a'
    }]
  };
  draw();
  const difference = (alt - base) * 12;
  $('#results').innerHTML = [
    ['Baseline ARR', base * 12],
    ['Scenario ARR', alt * 12],
    ['Change in ARR', difference],
    ['12-mo. contribution Δ', gain]
  ].map(([n, v], i) =>
    `<section class="card stat"><div class="name">${n}</div><div class="value ${i>1?(v<0?'down':'up'):''}" title="${usd(v)}">${i>1?signed(v,compact):compact(v)}</div><small>${i===3?'Cumulative':'End of month 12'}</small></section>`).join('');
  $('#decision').innerHTML = notice(Math.abs(gain) < .01 ? 'Scenario matches the baseline' : gain > 0 ? 'Contribution improves' : 'Contribution declines',
    `This scenario changes first-year contribution by ${usd(gain)}. Baseline churn is ${pct(a.churn,2)} and monthly acquisition spend is ${usd(a.cost)}. The workbook starts in Dec 2026 with a 5% price increase.`, 'RevenueOS.xlsx', 'Excel model');
  $('#schedule').innerHTML = table(['Month', 'Baseline MRR', 'Scenario MRR', 'Scenario ARR', 'Δ contribution'], schedule.map(([m, ...v]) => [m, ...v.map(usd)]));
}

function downloadPlan() {
  const csv = ['Month,Baseline MRR,Scenario MRR,Scenario ARR,Delta contribution', ...schedule.map(([m, ...r]) => [m, ...r.map(n => n.toFixed(2))].join(','))].join('\n');
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv], {
    type: 'text/csv'
  }));
  a.download = 'revenueos-forecast.csv';
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function render() {
  page = Object.hasOwn(pages, location.hash.slice(1)) ? location.hash.slice(1) : 'overview';
  historyRows = months.slice(0, Number(period.value) + 1);
  current = historyRows.at(-1);
  previous = historyRows.at(-2);
  channels = DATA.channels.filter(r => r.month === current.month).sort((a, b) => a.cost / a.added - b.cost / b.added);
  $('h1').textContent = pages[page];
  document.querySelectorAll('nav a').forEach(a => {
    if (a.hash === '#' + page) a.setAttribute('aria-current', 'page');
    else a.removeAttribute('aria-current');
  });
  chart = null;
  $('#app').innerHTML = ({
    overview,
    acquisition,
    retention,
    planner
  })[page]();
  if (page === 'planner') forecast();
  else draw();
}
window.onhashchange = () => {
  render();
  window.scrollTo(0, 0)
};
render();
