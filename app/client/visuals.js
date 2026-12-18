'use strict';
let splitBy = 'merchant';
function filtered(period = filters.period) {
  const annual = period === 'prior' || period === 'year';
  const rows = tx.filter((t) =>
    annual ? (period === 'year' ? t.month >= 12 : t.month < 12) : t.month === Number(period),
  );
  const tops =
    filters.category === 'Other'
      ? grouped(rows, 'cat')
          .slice(0, 4)
          .map((g) => g[0])
      : [];
  return rows.filter(
    (t) =>
      (filters.issue === null || issues[filters.issue].match(t)) &&
      (!filters.member || holders[t.card] === filters.member) &&
      (filters.card === '' || t.card === Number(filters.card)) &&
      (!filters.category ||
        (filters.category === 'Other' ? !tops.includes(t.cat) : t.cat === filters.category)) &&
      (!filters.kind || (filters.kind === 'recurring' ? t.rec : !t.rec)) &&
      t.merchant.toLowerCase().includes(filters.q.toLowerCase().trim()) &&
      (!filters.merchant || filters.merchant === t.merchant),
  );
}
const range12 = Array.from({ length: 12 }, (_, i) => 12 + i);
function segment(choices, value, action, name) {
  return (
    '<div role="group" aria-label="' +
    name +
    '" class="segment">' +
    choices
      .map(
        ([key, part]) =>
          '<button aria-pressed="' +
          (value === key) +
          '" data-act="' +
          action +
          ':' +
          key +
          '">' +
          part +
          '</button>',
      )
      .join('') +
    '</div>'
  );
}
function periodPlot(rows, prior) {
  const annual = filters.period === 'year',
    idx = +filters.period;
  const vals = range12.map((m) => sum(filtered(m))),
    high = Math.max(1, ...vals),
    low = Math.min(0, ...vals),
    span = high - low;
  const diff = sum(rows) - sum(prior),
    prev = annual ? 'prior 12 months' : label(idx - 1);
  const bars = range12
    .map((m, j) => {
      const value = vals[j],
        name = label(m) + ' · ' + money(value),
        active = m === idx;
      return (
        '<button class="column ' +
        (annual ? 'yearly' : active ? 'highlight' : '') +
        '" aria-label="' +
        name +
        '" aria-pressed="' +
        active +
        '" data-act="monthBar:' +
        m +
        '"><span class="colPlot"><i style="bottom:' +
        ((Math.min(value, 0) - low) / span) * 100 +
        '%;height:' +
        (Math.abs(value) / span) * 100 +
        '%"></i></span><span class="colName">' +
        short(m) +
        '</span><span class="hoverValue">' +
        name +
        '</span></button>'
      );
    })
    .join('');
  const filter = filters.merchant
    ? act('merchant:', safe(filters.merchant) + icon('X', 15), 'filterChip', 'Clear merchant filter')
    : '';
  return (
    '<section class="panel movement"><div class="periodSummary"><div><h2>' +
    (annual ? 'Annual spending' : 'Monthly spending') +
    '</h2><div class="small">' +
    (annual ? 'Dec 2025 – Nov 2026' : mLabel(idx)) +
    '</div></div><div><div class="monthValue money">' +
    money(sum(rows)) +
    '</div><div class="small changeText">' +
    (diff === 0 ? 'Same as ' : money(Math.abs(diff)) + (diff < 0 ? ' less than ' : ' more than ')) +
    prev +
    '</div></div>' +
    filter +
    '</div><div class="historyPlot"><div class="spread"><span class="meta">Dec 2025 – Nov 2026</span>' +
    act('monthBar:year', 'Full year', 'link' + (annual ? ' chosenPeriod' : '')) +
    '</div><div class="monthBars" >' +
    bars +
    '</div></div></section>'
  );
}
function rankChart(rows, prior, field) {
  const cats = field === 'cat',
    cards = field === 'card',
    totals = grouped(rows, field).slice(0, 5),
    last = Object.fromEntries(grouped(prior, field));
  const ceiling = Math.max(1, ...totals.flatMap(([key, v]) => [Math.abs(v), Math.abs(last[key] || 0)]));
  const priorName = filters.period === 'year' ? 'Prior year' : short(+filters.period - 1),
    periodName = filters.period === 'year' ? 'Last 12 months' : short(+filters.period);
  const subtitle = cats
    ? '<div class="row meta"><span class="currentKey"></span>' +
      periodName +
      '<i class="priorKey"></i>' +
      priorName +
      '</div>'
    : segment(
        [
          ['merchant', 'Merchants'],
          ['card', 'Cards'],
        ],
        field,
        'split',
        'Group spending by',
      );
  const blocks = totals
    .map(([k, v]) => {
      const a = last[k] || 0,
        name = cards ? abbr[k] : k;
      const action = cats
        ? 'filterCat:' + k
        : cards
          ? 'filterCard:' + k
          : 'merchant:' + encodeURIComponent(k);
      const color = cats ? tone(k) : cards ? ['#24497a', '#d2a055', '#06798d', '#424d60'][k] : '#15887b';
      const width = (n) => (Math.abs(n) / ceiling) * 100;
      const active = k === (cats ? filters.category : cards ? filters.card : filters.merchant);
      return act(
        action,
        '<span class="rankLabel">' +
          (cards ? mini(k) : '') +
          safe(name) +
          (active ? icon('X', 15) : '') +
          '</span><span class="rankTrack"><i style="width:' +
          width(v) +
          '%;background:' +
          (v < 0 ? '#b76a65' : color) +
          '"></i>' +
          (cats && a ? '<em style="left:' + width(a) + '%"></em>' : '') +
          '</span><span class="money">' +
          money(v) +
          '</span>',
        'rankRow',
        name + ' · ' + periodName + ' ' + money(v) + ' · ' + priorName + ' ' + money(a),
      );
    })
    .join('');
  return (
    '<section class="panel ranking"><div class="titlebar"><h2>' +
    (cats ? 'By category' : cards ? 'By card' : 'Top merchants') +
    '</h2>' +
    subtitle +
    '</div><div class="rankList">' +
    blocks +
    '</div></section>'
  );
}
function exploreCharts(rows) {
  const prior = filtered(filters.period === 'year' ? 'prior' : +filters.period - 1);
  return (
    periodPlot(rows, prior) +
    (rows.length
      ? '<div class="exploreGrid rankGrid">' +
        rankChart(rows, prior, 'cat') +
        rankChart(rows, prior, splitBy) +
        '</div>'
      : '')
  );
}
function pricePlot(i) {
  const data = range12.map((m) => sum(tx.filter((t) => t.month === m && issues[i].match(t))));
  const low = Math.min(...data),
    high = Math.max(...data),
    at = data.findIndex((v) => v === high);
  const y = (v) => 78 - (54 * (v - low)) / Math.max(1, high - low),
    x = (j) => j * 40 + 10;
  const steps = data.map((v, j) => (j === 0 ? 'M10 ' + y(v) : 'H' + x(j) + 'V' + y(v))).join('');
  const story = label(12 + at) + ' · +' + money(high - low, true) + '/mo';
  return (
    '<div class="pricePlot"><div class="spread"><b>Monthly charge</b><span class="changeTag">' +
    story +
    '</span></div><div class="step"><div class="stepPrices"><span>' +
    money(high, true) +
    '</span><span>' +
    money(low, true) +
    '</span></div><div class="stepArea"><svg role="img" aria-label="Monthly charge changed from ' +
    money(low) +
    ' to ' +
    money(high) +
    ' in ' +
    mLabel(12 + at) +
    '" viewBox="0 0 460 98" preserveAspectRatio="none"><path d="M0 24H460M0 78H460" stroke="#cedad9" stroke-dasharray="4 4"/><path d="' +
    steps +
    ' V98H10Z" fill="#58b8a9" opacity=".13"/><path d="' +
    steps +
    '" fill="none" stroke="#087e70" stroke-width="3" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>' +
    data
      .map(
        (v, j) =>
          '<circle cx="' +
          x(j) +
          '" cy="' +
          y(v) +
          '" r="' +
          (j === at ? 6 : 3.5) +
          '" fill="' +
          (j === at ? '#be6a15' : '#087e70') +
          '"><title>' +
          label(j + 12) +
          ' · ' +
          money(v) +
          '</title></circle>',
      )
      .join('') +
    '</svg><div class="stepLabels"><span>Dec</span><span>Mar</span><span>Jun</span><span>Sep</span><span>Nov</span></div></div></div></div>'
  );
}
function opportunityPlot(i, rows) {
  if (i === 0) {
    const rates = issues[0].rates;
    return (
      '<div class="compareBox gains">' +
      [1, 2]
        .map(
          (j) =>
            '<div>' +
            compareRow(
              j,
              (j === 1 ? 'Current' : 'Alternative') + ' · ' + rates[j - 1] + '%',
              money((sum(rows) * rates[j - 1]) / 100),
            ) +
            '<div class="gainTrack"><i style="width:' +
            (rates[j - 1] * 100) / Math.max(...rates) +
            '%"></i></div></div>',
        )
        .join('') +
      '</div>'
    );
  }
  if ([2, 4].includes(i)) return pricePlot(i);
  const periods = range12.slice(-6);
  return (
    '<div class="compareBox overlap"><div class="overlapKey"><b>Months billed</b><div>' +
    periods.map((m) => '<span>' + short(m) + '</span>').join('') +
    '</div></div>' +
    rows
      .map((t) => {
        const bills = periods.map((m) =>
          tx.find((r) => r.month === m && r.card === t.card && issues[i].match(r)),
        );
        return (
          '<div class="overlapItem">' +
          compareRow(t.card, holders[t.card] + ' · ' + dateLabel(t.date, true), money(t.amt)) +
          '<div class="monthsPaid">' +
          bills
            .map(
              (b, j) =>
                '<span class="' +
                (b ? 'paid' : '') +
                '" title="' +
                label(periods[j]) +
                ' · ' +
                (b ? money(b.amt) : 'No charge') +
                '">' +
                (b ? icon('Check', 15, 2.4) : '–') +
                '</span>',
            )
            .join('') +
          '</div></div>'
        );
      })
      .join('') +
    '</div>'
  );
}
