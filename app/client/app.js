'use strict';
const $ = (s) => document.querySelector(s),
  $$ = (s) => Array.from(document.querySelectorAll(s));
const icon = (n, size = 19, w = 1.8) =>
  '<svg aria-hidden="true" width="' +
  size +
  '" height="' +
  size +
  '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="' +
  w +
  '" stroke-linecap="round" stroke-linejoin="round">' +
  icons[n] +
  '</svg>';
const safe = (t) =>
  String(t).replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  );
const money = (v, rounded = false) =>
  (v / 100).toLocaleString('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: rounded ? 0 : 2,
    maximumFractionDigits: rounded ? 0 : 2,
  });
const sum = (a) => a.reduce((s, t) => s + t.amt, 0),
  dateLabel = (d, yr = false) =>
    new Date(d + 'T12:00:00').toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      ...(yr ? { year: 'numeric' } : {}),
    });
const months = [
  'January',
  'February',
  'March',
  'April',
  'May',
  'June',
  'July',
  'August',
  'September',
  'October',
  'November',
  'December',
];
const mm = (i) => months[(i + 11) % 12],
  year = (i) => 2024 + Math.floor((i + 11) / 12),
  mLabel = (i) => mm(i) + ' ' + year(i),
  short = (i) => mm(i).slice(0, 3),
  label = (i) => short(i) + ' ' + year(i);
let cardNames, abbr, holders, last, tx, categories, issues, estimatesByCard;
function startDashboard(demo) {
  publicDemo = demo.publicDemo || null;
  cardNames = demo.cards.map((card) => card.name);
  abbr = demo.cards.map((card) => card.abbr);
  holders = demo.cards.map((card) => card.holder);
  last = demo.cards.map((card) => card.last4);
  estimatesByCard = demo.stats;
  tx = demo.entries
    .map(([date, merchant, amt, cat, sub, card, rec, type], id) => ({
      date,
      merchant,
      amt,
      cat,
      sub,
      card,
      member: holders[card],
      rec,
      type,
      id,
      day: +date.slice(-2),
      month: (+date.slice(0, 4) - 2024) * 12 + Number(date.slice(5, 7)) - 12,
    }))
    .reverse();
  categories = [...new Set(tx.map((t) => t.cat))].sort();
  issues = buildFindings(tx, demo.kidsRates);
  fromHash();
  window.addEventListener('popstate', fromHash);
  document.fonts.ready.then(() => drawTrend($('#trend')));
}
const tones = {
  Kids: '#007e73',
  Groceries: '#6a78d4',
  Shopping: '#f2ac53',
  Dining: '#da7587',
  Transportation: '#669bd6',
  Insurance: '#44997d',
  Subscriptions: '#9665c4',
  Travel: '#ad8042',
  Home: '#478998',
  'Bills & Utilities': '#1887ab',
  Other: '#99a9b8',
};
const tone = (k) => tones[k] || '#8497a9';
const catIcon = {
  Groceries: 'ShoppingBasket',
  Kids: 'Baby',
  Dining: 'Utensils',
  Home: 'House',
  Transportation: 'CarFront',
  Subscriptions: 'TvMinimal',
  Shopping: 'ShoppingBag',
  Insurance: 'ShieldCheck',
  Healthcare: 'HeartPulse',
  'Bills & Utilities': 'Wifi',
  Travel: 'Palmtree',
  'Gifts & Donations': 'Gift',
  Entertainment: 'Clapperboard',
};
const pages = [
  ['Overview', 'LayoutGrid'],
  ['Explore', 'ChartColumnBig'],
  ['Opportunities', 'Lightbulb'],
  ['My wallet', 'Wallet'],
];
const slugs = ['overview', 'explore', 'opportunities', 'wallet'];
let current = 0,
  mo = 23,
  filters = {},
  active = 0,
  selected = -1,
  pg = 0;
let reviewed = new Set();
function sel(name, items, val, act, ic = '') {
  return (
    '<label class="selector">' +
    (ic ? '<span class="leftIcon">' + icon(ic, 17) + '</span>' : '') +
    '<select aria-label="' +
    name +
    '" data-change="' +
    act +
    '">' +
    items
      .map(
        ([k, s]) =>
          '<option value="' +
          safe(k) +
          '" ' +
          (String(k) === String(val) ? 'selected' : '') +
          '>' +
          safe(s) +
          '</option>',
      )
      .join('') +
    '</select>' +
    icon('ChevronDown', 16) +
    '</label>'
  );
}
const monthPicker = () =>
  sel(
    'Month',
    Array.from({ length: 12 }, (_, i) => [23 - i, mLabel(23 - i)]),
    mo,
    'month',
    'CalendarDays',
  );
const act = (id, str, cl = 'link', lab = '') =>
  '<button class="' +
  cl +
  '" data-act="' +
  safe(id) +
  '"' +
  (lab ? ' aria-label="' + safe(lab) + '" title="' + safe(lab) + '"' : '') +
  '>' +
  str +
  '</button>';
const disc = (ic, c, b) =>
  '<span class="disc" style="--tone:' + c + ';--tint:' + b + '">' + icon(ic, 23, 1.9) + '</span>';
const dots = (c) => '<span class="dot" style="background:' + c + '"></span>';
const details = (id) => act('info:' + id, icon('Info', 16), 'blankIcon', 'How this works');
function title(t, right = '', p = '') {
  return (
    '<div class="heading"><div><h1>' +
    t +
    '</h1>' +
    (p ? '<p>' + p + '</p>' : '') +
    '</div>' +
    (right ? '<div class="row">' + right + '</div>' : '') +
    '</div>'
  );
}
function navbar() {
  $('#topbar').innerHTML =
    '<a class="brand" href="#overview" data-act="nav:0"><span class="mark"><i></i><i></i><i></i></span>AI Finance Hub</a><nav aria-label="Main">' +
    pages
      .map(
        ([name, ic], i) =>
          '<a ' +
          (i === current ? 'class="active" aria-current="page" ' : '') +
          'href="#' +
          slugs[i] +
          '" data-act="nav:' +
          i +
          '">' +
          icon(ic, 18, 1.95) +
          name +
          '</a>',
      )
      .join('') +
    '</nav><div class="family"><span class="avatars"><span class="person">M</span><span class="person">S</span></span><span>Mike &amp; Sara<small>Demo household</small></span></div>';
}
function plastic(i, fan = false) {
  const names = ['CHASE', 'AMEX', 'citi', 'DISC<span>O</span>VER'];
  return (
    '<button aria-label="View ' +
    cardNames[i] +
    ' ending in ' +
    last[i] +
    '" data-act="card:' +
    i +
    '" class="plastic p' +
    i +
    '" style="--turn:' +
    [-13, -5, 4, 12][i] +
    'deg;--offset:' +
    [1.7, 19.5, 37.5, 55][i] +
    '%;--shift:' +
    [3, -2.6, -2, 4.2][i] +
    '%"><canvas aria-hidden="true" data-plastic="' +
    i +
    '"></canvas><span class="issuer">' +
    names[i] +
    '</span><i class="chip"></i><span class="last">•• ' +
    last[i] +
    '</span><span class="holder">' +
    holders[i] +
    '</span></button>'
  );
}
function drawCard(cv) {
  const i = +cv.dataset.plastic,
    w = 720,
    h = 454;
  csize(cv, w, h);
  const g = cv.getContext('2d');
  const colors = [
    ['#071c44', '#163d78', '#256ab1', '#113061'],
    ['#9a6824', '#f2d08f', '#ffe7bb', '#bd8d47'],
    ['#073c56', '#086f86', '#34bac1', '#025270'],
    ['#161927', '#3e475a', '#272e40', '#181c2d'],
  ][i];
  const gr = g.createLinearGradient(0, 0, w, h);
  colors.forEach((c, i) => gr.addColorStop([0, 0.33, 0.65, 1][i], c));
  g.fillStyle = gr;
  g.fillRect(0, 0, w, h);
  if (i === 0) {
    for (let j = 0; j < 9; j++) {
      g.fillStyle = 'rgba(6,27,63,' + (0.025 + j * 0.015) + ')';
      g.beginPath();
      g.moveTo(-80, h + 10);
      g.lineTo(w, 20 - j * 20);
      g.lineTo(w, h + 10);
      g.fill();
    }
  }
  if (i === 1) {
    g.strokeStyle = '#ffe9c9aa';
    g.lineWidth = 3;
    g.beginPath();
    g.roundRect(16, 16, w - 32, h - 32, 33);
    g.stroke();
    g.lineWidth = 1.3;
    g.strokeStyle = '#56360466';
    g.beginPath();
    g.roundRect(21, 21, w - 42, h - 42, 29);
    g.stroke();
  }
  if (i === 3) {
    let edge = g.createLinearGradient(w * 0.38, 0, w, h);
    edge.addColorStop(0, '#e6763d');
    edge.addColorStop(0.55, '#ffad69');
    edge.addColorStop(1, '#d6591f');
    g.fillStyle = edge;
    g.beginPath();
    g.arc(733, 472, 275, 0, Math.PI * 2);
    g.fill();
  }
  g.save();
  g.lineWidth = 1.35;
  for (let j = 0; j < 65; j++) {
    g.beginPath();
    g.strokeStyle = i === 1 ? 'rgba(97,58,15,.22)' : 'rgba(255,255,255,.24)';
    if (i === 0) {
      g.moveTo(-12, 460 + j * 4);
      g.bezierCurveTo(180, 170 + j * 5, 460, 410 - j * 5, 755, -155 + j * 6);
    }
    if (i === 1) {
      g.ellipse(403, 226, 90 + j * 2.4, 107 + j * 2.6, (Math.PI * j) / 40, 0, 2 * Math.PI);
    }
    if (i === 2) {
      g.moveTo(-10, 410 + j * 3);
      g.bezierCurveTo(290, 475 - j * 6, 522, 530 - j * 11, 728, 123 - j * 4);
    }
    if (i === 3) {
      g.ellipse(787, 480, 342 + j * 4, 211 + j * 4, -0.65 + 0.005 * j, 0, Math.PI * 2);
    }
    g.stroke();
  }
  g.restore();
  const img = g.getImageData(0, 0, w, h);
  let seed = 91;
  for (let j = 0; j < img.data.length; j += 4) {
    seed = (seed * 16807) % 2147483647;
    let z = (seed / 2147483647) * 12 - 6;
    for (let k = 0; k < 3; k++) img.data[j + k] += z;
  }
  g.putImageData(img, 0, 0);
}
function csize(cv, w, h) {
  cv.width = w;
  cv.height = h;
}
function issueRow(i, side = false) {
  const o = issues[i];
  return act(
    'issue:' + i,
    disc(o.icon, o.tone, o.tint) +
      '<span class="blurb"><strong>' +
      o.title +
      '</strong><small>' +
      (reviewed.has(i) ? 'Reviewed' : side ? o.type : o.desc) +
      '</small></span><span class="right"><span class="money">' +
      money(o.val, true) +
      '</span><small>' +
      o.impact +
      '</small></span>' +
      (side ? '' : icon('ChevronRight', 18)),
    'issue' + (side && active === i ? ' chosen' : ''),
  );
}
function grouped(rows, field) {
  const m = {};
  for (const r of rows) m[r[field]] = (m[r[field]] || 0) + r.amt;
  return Object.entries(m).sort((a, b) => b[1] - a[1]);
}
function breakdown(rows) {
  const total = sum(rows),
    cats = grouped(rows, 'cat'),
    top = cats.slice(0, 4),
    rest = total - top.reduce((s, x) => s + x[1], 0);
  if (rest) top.push(['Other', rest]);
  return (
    '<div class="breakdown">' +
    top
      .map(
        ([k, v]) =>
          '<button data-act="cat:' +
          k +
          '" aria-label="' +
          safe(k + ' ' + money(v)) +
          '" title="' +
          safe(k + ' · ' + money(v)) +
          '" style="background:' +
          tone(k) +
          ';flex:' +
          Math.max(0, v) +
          '"></button>',
      )
      .join('') +
    '</div><div class="catRows">' +
    top
      .map(([k, v]) =>
        act(
          'cat:' + k,
          dots(tone(k)) +
            '<span>' +
            safe(k) +
            '</span><span class="money">' +
            money(v, true) +
            '</span><span class="small">' +
            Math.round((v / total) * 100) +
            '%</span>',
          'catRow',
        ),
      )
      .join('') +
    '</div>'
  );
}
function overview() {
  let rows = tx.filter((t) => t.month === mo),
    old = tx.filter((t) => t.month === mo - 1),
    value = sum(rows),
    diff = value - sum(old),
    down = diff < 0;
  let picks = issues
    .map((_, i) => i)
    .filter((i) => !reviewed.has(i))
    .slice(0, 3);
  return (
    title(
      'Household overview',
      act('recap', icon('Printer', 18), 'square', 'Print monthly recap') + monthPicker(),
    ) +
    '<div class="overview"><section class="panel spending"><div class="titlebar"><h2 class="row">Total spending ' +
    details('spend') +
    '</h2><div class="legend"><span>' +
    mm(mo) +
    '</span><span>' +
    mm(mo - 1) +
    '</span></div></div><div class="summary"><span class="amount">' +
    money(value) +
    '</span><span class="delta ' +
    (down ? '' : 'rise') +
    '">' +
    icon(down ? 'ArrowDownRight' : 'ArrowUpRight', 17, 2.25) +
    Math.abs((diff / sum(old)) * 100).toFixed(1) +
    '%</span></div><div class="small">' +
    money(Math.abs(diff)) +
    (down ? ' less' : ' more') +
    ' than ' +
    mm(mo - 1) +
    '</div><div class="chart"><canvas id="trend" tabindex="0" aria-label="Cumulative spending for ' +
    mLabel(mo) +
    ' compared with ' +
    mLabel(mo - 1) +
    '. Use left and right keys to see daily totals."></canvas><div hidden class="tip"></div></div></section>' +
    '<section class="panel walletIntro"><div class="titlebar"><div><h2>My wallet</h2><div class="meta" style="margin-top:5px">4 cards across 2 cardholders</div></div>' +
    act('nav:3', 'View wallet') +
    '</div><div class="fan">' +
    cardNames.map((_, i) => plastic(i, true)).join('') +
    '</div>' +
    act('ask:-1', icon('Sparkles', 19) + 'Ask my cards', 'cta') +
    '</section>' +
    '<section class="panel reviews"><div class="titlebar"><h2 class="row">Worth reviewing ' +
    details('review') +
    '</h2>' +
    act('nav:2', 'View all') +
    '</div>' +
    (mo === 23 ? '' : '<small class="asof">Based on the latest 12 months through Nov 2026</small>') +
    '<div class="reviewList">' +
    (picks.length
      ? picks.map((i) => issueRow(i)).join('')
      : '<p class="empty">You’ve reviewed all five items.</p>') +
    '</div></section>' +
    '<section class="panel categories"><div class="titlebar"><h2>Spending by category</h2>' +
    act('alltx', 'Explore') +
    '</div>' +
    breakdown(rows) +
    '</section></div>'
  );
}

function cumulative(m) {
  let s = 0,
    n = new Date(year(m), ((m + 11) % 12) + 1, 0).getDate();
  return Array.from(
    { length: n },
    (_, i) => (s += sum(tx.filter((t) => t.month === m && t.day === i + 1))),
  );
}
function drawTrend(cv, pick = -1) {
  if (!cv) return;
  const w = cv.clientWidth,
    h = cv.clientHeight,
    dpr = Math.min(devicePixelRatio || 1, 3);
  csize(cv, Math.round(w * dpr), Math.round(h * dpr));
  const g = cv.getContext('2d');
  g.scale(dpr, dpr);
  const a = cumulative(mo),
    b = cumulative(mo - 1),
    hi = Math.max(...a, ...b),
    step = Math.ceil(hi / 4 / 50000) * 50000,
    top = 10,
    left = 43,
    bottom = h - 28,
    end = w - 13;
  const days = Math.max(a.length, b.length);
  const x = (i) => left + (i * (end - left)) / (days - 1),
    y = (v) => bottom - (v / (4 * step)) * (bottom - top);
  g.font = '12px DM, sans-serif';
  g.fillStyle = '#697d88';
  g.textBaseline = 'middle';
  g.textAlign = 'right';
  for (let j = 0; j < 5; j++) {
    const py = y(j * step);
    g.fillText(j === 0 ? '$0' : '$' + (j * step) / 100000 + 'k', left - 10, py);
    g.beginPath();
    g.lineWidth = 1;
    g.strokeStyle = '#dfe7e7';
    g.setLineDash(j === 0 ? [] : [3, 4]);
    g.moveTo(left, py);
    g.lineTo(end, py);
    g.stroke();
  }
  g.setLineDash([]);
  g.textAlign = 'center';
  for (let k = 0; k <= 5; k++) {
    let i = Math.round(((a.length - 1) * k) / 5);
    g.fillText(k === 0 ? short(mo) + ' 1' : i + 1 + '', x(i), h - 8);
  }
  function path(arr, col, dash) {
    const points = new Path2D();
    points.moveTo(left, y(arr[0]));
    for (let i = 1; i < arr.length; i++) {
      const p = y(arr[Math.min(i - 1, arr.length - 1)]),
        q = y(arr[Math.min(i, arr.length - 1)]),
        mid = (x(i - 1) + x(i)) * 0.5;
      points.bezierCurveTo(mid, p, mid, q, x(i), q);
    }
    if (!dash) {
      let fill = new Path2D(points);
      fill.lineTo(x(arr.length - 1), bottom);
      fill.lineTo(left, bottom);
      fill.closePath();
      const grad = g.createLinearGradient(0, top, 0, bottom);
      grad.addColorStop(0, '#04b59e55');
      grad.addColorStop(1, '#04b59e05');
      g.fillStyle = grad;
      g.fill(fill);
    }
    g.setLineDash(dash ? [5, 5] : []);
    g.lineWidth = dash ? 2.2 : 3;
    g.lineCap = 'round';
    g.lineJoin = 'round';
    g.strokeStyle = col;
    g.stroke(points);
    g.setLineDash([]);
  }
  path(b, '#9cabb4', true);
  path(a, '#008776', false);
  const i = pick < 0 ? a.length - 1 : Math.max(0, Math.min(a.length - 1, pick)),
    px = x(i),
    py = y(a[i]),
    tip = $('.tip');
  if (pick >= 0) {
    g.beginPath();
    g.strokeStyle = '#74a8a2';
    g.lineWidth = 1;
    g.moveTo(px, top);
    g.lineTo(px, bottom);
    g.stroke();
    tip.innerHTML =
      '<strong>' +
      short(mo) +
      ' ' +
      (i + 1) +
      '</strong> &nbsp; ' +
      money(a[i]) +
      (i < b.length ? '<br>' + short(mo - 1) + ' ' + (i + 1) + ' &nbsp; ' + money(b[i]) : '');
    tip.hidden = false;
    tip.style.left = Math.max(0, Math.min(px - 60, w - tip.offsetWidth)) + 'px';
    tip.style.top = Math.max(0, py - 78) + 'px';
  } else tip.hidden = true;
  g.beginPath();
  g.arc(px, py, 5.3, 0, Math.PI * 2);
  g.fillStyle = '#058879';
  g.fill();
  g.lineWidth = 2;
  g.strokeStyle = 'white';
  g.stroke();
  cv.onpointermove = (e) =>
    drawTrend(
      cv,
      Math.max(
        0,
        Math.round(((e.clientX - cv.getBoundingClientRect().left - left) / (end - left)) * (days - 1)),
      ),
    );
  cv.onpointerleave = () => drawTrend(cv);
  cv.onblur = () => drawTrend(cv);
  cv.onkeydown = (e) => {
    if (e.key === 'Escape') drawTrend(cv);
    if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
      e.preventDefault();
      drawTrend(cv, Math.max(0, Math.min(a.length - 1, i + (e.key === 'ArrowLeft' ? -1 : 1))));
    }
  };
}
function resetFilters() {
  filters = {
    period: String(mo), member: '', card: '', category: '', merchant: '', q: '', issue: null, kind: '',
  };
  splitBy = 'merchant';
  pg = 0;
}
function selectCategory(category) {
  filters.category = category;
  if ((!category || category === 'Other') && splitBy === 'member') splitBy = 'merchant';
  // Keep the same categories when comparing periods or opening a month bar.
  filters.excluded = category === 'Other'
    ? grouped(periodRows(filters.period), 'cat').slice(0, 4).map(([name]) => name)
    : [];
}
resetFilters();
// A View charges link starts on the exact rows used by the finding. Exploring
// the wider category is an explicit action and keeps the finding's time range.
function chargeEvidence(index) {
  const finding = issues[index],
    rows = evidence(index),
    category = rows[0].cat;
  const monthly = filters.period !== 'year';
  const note = monthly
    ? '<p class="small">The charges show what was billed. They can’t tell us whether the household needs both plans.</p>'
    : '';
  return (
    '<div class="stack chargeEvidence"><div class="spread">' +
    act('issue:' + index, icon('ChevronLeft', 17) + 'Back to review') +
    act('exploreCategory:' + category, 'Explore all ' + safe(category.toLowerCase()) + icon('ChevronRight', 17)) +
    '</div><div class="spread"><div><h1>' + safe(finding.title) +
    '</h1><small>' + safe(finding.date) + ' · Charges behind this opportunity</small></div>' +
    '<div class="right"><b class="money">' + money(sum(rows)) + '</b><small>' +
    (monthly ? 'Combined cost this month' : 'Total charged over 12 months') +
    '</small></div></div><div id="results">' + results() + '</div>' + note + '</div>'
  );
}
function explore() {
  if (filters.issue !== null) return chargeEvidence(filters.issue);
  const periods = [
    ['year', 'Dec 2025 – Nov 2026'],
    ...Array.from({ length: 12 }, (_, i) => [23 - i, mLabel(23 - i)]),
  ];
  return (
    title('Explore', sel('Period', periods, filters.period, 'period', 'CalendarDays')) +
    '<div class="stack"><div class="cluster filters"><label class="search">' +
    icon('Search', 18) +
    '<input id="search" placeholder="Search merchants" aria-label="Search merchants" type="search" value="' +
    safe(filters.q) +
    '"></label>' +
    sel(
      'Cardholder',
      [
        ['', 'All members'],
        ['Mike', 'Mike'],
        ['Sara', 'Sara'],
      ],
      filters.member,
      'member',
    ) +
    sel('Card', [['', 'All cards'], ...cardNames.map((n, i) => [i, n])], filters.card, 'card') +
    sel(
      'Category',
      [['', 'All categories'], ...categories.map((c) => [c, c]), ['Other', 'Other categories']],
      filters.category,
      'category',
    ) +
    sel(
      'Charge type',
      [
        ['', 'All charges'],
        ['recurring', 'Recurring'],
        ['once', 'One-time'],
      ],
      filters.kind,
      'kind',
    ) +
    act('reset', 'Reset') +
    '</div><div id="results" class="stack">' +
    results() +
    '</div></div>'
  );
}
function results() {
  const rows = filters.issue === null ? filtered() : evidence(filters.issue),
    from = pg * 8;
  const table = rows
    .slice(from, from + 8)
    .map((t) =>
      act(
        'tx:' + t.id,
        '<span class="merch">' +
          disc(catIcon[t.cat] || 'Store', tone(t.cat), tone(t.cat) + '14') +
          '<span><strong>' +
          safe(t.merchant) +
          '</strong><small>' +
          dateLabel(t.date, true) +
          ' · ' +
          holders[t.card] +
          '</small></span></span><span class="tdate">' +
          dateLabel(t.date, true) +
          '</span><span class="tcat">' +
          dots(tone(t.cat)) +
          safe(t.cat) +
          '</span><span class="tcard">' +
          mini(t.card) +
          abbr[t.card] +
          '</span><span class="tperson">' +
          holders[t.card] +
          '</span><span class="money ' +
          (t.amt < 0 ? 'green' : '') +
          '">' +
          money(t.amt) +
          '</span>' +
          icon('ChevronRight', 16),
        'txRow',
      ),
    )
    .join('');
  return (
    (filters.issue === null ? exploreCharts(rows) : '') +
    '<section class="panel ledger"><div class="titlebar"><h2>Transactions <span class="count">' +
    rows.length.toLocaleString() +
    '</span></h2><span class="small">' +
    (rows.length
      ? from + 1 + '–' + Math.min(from + 8, rows.length) + ' of ' + rows.length.toLocaleString()
      : '') +
    '</span></div>' +
    (rows.length
      ? '<div class="txRow txHead"><span>Merchant</span><span class="tdate">Date</span><span class="tcat">Category</span><span class="tcard">Card</span><span class="tperson">Member</span><span class="right">Amount</span><span></span></div>' +
        table +
        (rows.length > 8
          ? '<div class="pager"><button class="control" data-act="prev" ' +
            (pg ? '' : 'disabled') +
            '>Previous</button><span class="small">Page ' +
            (pg + 1) +
            ' of ' +
            Math.ceil(rows.length / 8) +
            '</span><button class="control" data-act="next" ' +
            (from + 8 < rows.length ? '' : 'disabled') +
            '>Next</button></div>'
          : '')
      : '<div class="empty"><p>No charges match this selection.</p>' +
        act('reset', 'Clear filters') +
        '</div>') +
    '</section>'
  );
}
const mini = (i) => '<i class="mini m' + i + '"></i>';
function compareRow(i, k, a) {
  return (
    '<div class="priceLine">' +
    mini(i) +
    '<div><b>' +
    abbr[i] +
    ' •• ' +
    last[i] +
    '</b><small>' +
    k +
    '</small></div><b class="money">' +
    a +
    '</b></div>'
  );
}
function opportunities() {
  return (
    title(
      'Opportunities',
      '',
      'Review possible duplicates, price changes and card rewards through November 2026.',
    ) +
    '<div class="opGrid"><section class="panel side"><div class="titlebar"><h2>Household findings</h2><span class="small">' +
    (issues.length - reviewed.size) +
    ' to review</span></div><div class="reviewList">' +
    issues.map((_, i) => issueRow(i, true)).join('') +
    '</div></section><section class="panel detailed" id="detail">' +
    detail(active) +
    '</section></div>'
  );
}

const modal = $('#modal');
function popup(t, body) {
  modal.innerHTML =
    '<div class="spread"><h2>' +
    t +
    '</h2>' +
    act('close', icon('X', 21), 'blankIcon', 'Close') +
    '</div>' +
    body;
  if (!modal.open) modal.showModal();
}
function showTx(id) {
  let t = tx.find((t) => t.id === id);
  const pairs = [
    ['Date', dateLabel(t.date, true)],
    ['Category', t.cat + ' · ' + t.sub],
    ['Cardholder', holders[t.card]],
    ['Card', cardNames[t.card] + ' •• ' + last[t.card]],
    [
      'Type',
      t.type === 'purchase'
        ? t.rec
          ? 'Recurring purchase'
          : 'One-time purchase'
        : t.type === 'refund'
          ? 'Refund'
          : t.type === 'interest' ? 'Interest' : 'Fee',
    ],
  ];
  popup(
    'Transaction details',
    '<div class="modalInfo"><h3>' +
      safe(t.merchant) +
      '</h3><div class="number">' +
      money(t.amt) +
      '</div></div>' +
      pairs
        .map(([n, v]) => '<div class="spread fact"><span>' + n + '</span><b>' + safe(v) + '</b></div>')
        .join('') +
      '<div class="cluster actions">' +
      act('ask:' + t.card, icon('Sparkles', 17) + 'Ask about this card', 'cta') +
      act('close', 'Done', 'control') +
      '</div>',
  );
}
function recap() {
  let rows = tx.filter((t) => t.month === mo);
  popup(
    mLabel(mo) + ' recap',
    '<div class="modalInfo"><span>Mike &amp; Sara · ' +
      rows.length +
      ' transactions</span><div class="number">' +
      money(sum(rows)) +
      '</div></div>' +
      grouped(rows, 'cat')
        .map(
          ([n, v]) =>
            '<div class="spread fact"><span>' + safe(n) + '</span><b>' + money(v) + '</b></div>',
        )
        .join('') +
      '<div class="cluster actions">' +
      act('print', icon('Printer', 17) + 'Print recap', 'cta') +
      act('close', 'Close', 'control') +
      '</div>',
  );
}
function draw() {
  navbar();
  document.title = pages[current][0] + ' · AI Finance Hub';
  $('#main').innerHTML = [overview, explore, opportunities, wallet][current]();
  $$('canvas[data-plastic]').forEach(drawCard);
  drawTrend($('#trend'));
  restoreChat();
}
function go(idx, focus = '') {
  if (modal.open) modal.close();
  current = idx;
  let hash = '#' + slugs[idx];
  if (location.hash !== hash) history.pushState(null, '', hash);
  draw();
  $('#viewport').scrollTop = 0;
  if (focus && (innerWidth < 850 || focus === '#qa')) spot(focus);
}
function spot(selector) {
  requestAnimationFrame(() => {
    const el = $(selector);
    if (!el) return;
    el.scrollIntoView({ block: el.offsetHeight > innerHeight - 64 ? 'start' : 'nearest' });
  });
}
function rerun() {
  pg = 0;
  draw();
}
function xplore(o) {
  resetFilters();
  Object.assign(filters, o);
  if (o.category) selectCategory(o.category);
  go(1);
}
function openCard(i, from = false, focus = false) {
  selected = i;
  fromReview = from;
  if (from) startQuestion(suggestions()[0]);
  go(3, focus ? '#qa' : '');
}
function info(which) {
  popup(
    which === 'spend' ? 'Total spending' : 'Worth reviewing',
    '<p class="copy">' +
      (which === 'spend'
        ? 'Purchases, fees and interest minus refunds across all four cards. Card payments are excluded. The chart adds each day’s charges to the running monthly total. The dashed line shows the prior month, aligned by day.'
        : 'These household findings use charges through November 2026, regardless of the selected month. Each item shows a different kind of annual amount. A price increase is an added cost. Possible duplicates depend on whether you need both plans. Card rewards are estimates.') +
      '</p>',
  );
}
document.addEventListener('click', (e) => {
  const btn = e.target.closest('[data-act]');
  if (!btn || btn.disabled || e.metaKey || e.ctrlKey) return;
  e.preventDefault();
  const [k, arg] = btn.dataset.act.split(':'),
    n = +arg;
  switch (k) {
    case 'nav':
      if (n === 1 && (current !== 1 || filters.issue !== null)) resetFilters();
      if (n === 3) fromReview = false;
      go(n);
      break;
    case 'cat':
      xplore({ category: arg });
      break;
    case 'card':
      if (current === 3) chooseCard(selected === n ? -1 : n);
      else openCard(n);
      break;
    case 'ask':
      openCard(n, false, true);
      break;
    case 'why':
      if (!waiting) openCard(2, true, true);
      else go(3, '#qa');
      break;
    case 'question':
      sendMessage(suggestions()[n]);
      break;
    case 'clearChat':
      clearChat();
      break;
    case 'source':
      revealCitation(arg);
      break;
    case 'retry':
      if (!waiting) {
        selected = conversation[n].scope;
        sendMessage(conversation[n].text);
      }
      break;
    case 'benefit':
      if (!waiting) {
        selected = n;
        fromReview = false;
        startQuestion(suggestions()[0]);
        draw();
        spot('#qa');
      }
      break;
    case 'explain':
      estimates(n);
      break;
    case 'yearcard':
      xplore({ period: 'year', card: arg });
      break;
    case 'split':
      splitBy = arg;
      $('#results').innerHTML = results();
      $('[data-act="split:' + arg + '"]').focus({ preventScroll: true });
      break;
    case 'merchant': {
      const key = decodeURIComponent(arg);
      filters.merchant = filters.merchant === key ? '' : key;
      rerun();
      break;
    }
    case 'monthBar':
      filters.period = filters.period === arg ? 'year' : arg;
      if (filters.period !== 'year') mo = n;
      rerun();
      break;
    case 'cardtx':
      xplore({ card: arg });
      break;
    case 'alltx':
      xplore({});
      break;
    case 'issue':
      active = n;
      go(2, '#detail');
      break;
    case 'evidence':
      xplore({ issue: n, period: [1, 3].includes(n) ? '23' : 'year' });
      break;
    case 'exploreCategory':
      xplore({ category: arg, period: filters.period });
      break;
    case 'review':
      reviewed.has(n) ? reviewed.delete(n) : reviewed.add(n);
      draw();
      break;
    case 'info':
      arg === 'rewards' ? estimates() : info(arg);
      break;
    case 'reset':
      resetFilters();
      rerun();
      break;
    case 'filterCard':
      filters.card = filters.card === arg ? '' : arg;
      rerun();
      break;
    case 'filterMember':
      filters.member = filters.member === arg ? '' : arg;
      rerun();
      break;
    case 'filterCat':
      selectCategory(filters.category === arg ? '' : arg);
      rerun();
      spot('.categoryDetail');
      break;
    case 'tx':
      showTx(n);
      break;
    case 'prev':
    case 'next':
      pg += k === 'prev' ? -1 : 1;
      $('#results').innerHTML = results();
      $('.ledger').scrollIntoView({ block: 'start' });
      break;
    case 'close':
      modal.close();
      break;
    case 'recap':
      recap();
      break;
    case 'print':
      window.print();
      break;
  }
});
document.addEventListener('change', (e) => {
  const k = e.target.dataset.change;
  if (!k) return;
  let v = e.target.value;
  if (k === 'scope') return chooseCard(+v);
  if (k === 'month') mo = +v;
  else if (k === 'category') selectCategory(v);
  else {
    filters[k] = v;
    if (k === 'period') {
      if (v !== 'year') mo = +v;
    }
  }
  rerun();
});
document.addEventListener('input', (e) => {
  if (e.target.id === 'search') {
    filters.q = e.target.value;
    pg = 0;
    $('#results').innerHTML = results();
  }
});
modal.addEventListener('click', (e) => {
  if (e.target === modal) {
    let r = modal.getBoundingClientRect();
    if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom)
      modal.close();
  }
});
window.addEventListener('resize', () => drawTrend($('#trend')));
function fromHash() {
  current = Math.max(0, slugs.indexOf(location.hash.slice(1)));
  if (modal.open) modal.close();
  draw();
  $('#viewport').scrollTop = 0;
}
