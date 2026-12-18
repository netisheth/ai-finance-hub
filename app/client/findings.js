'use strict';

// The H4 fixture spans Dec 2024 through Nov 2026. Keep the comparison period
// independent of the month selected on Overview. All amounts are integer cents.
function buildFindings(transactions, kidsRates = [1, 2]) {
  const first = 12,
    lastMonth = 23;
  const yearLabel = label(first) + ' – ' + label(lastMonth);
  const amount = (cents) => money(cents, cents % 100 === 0);
  const recent = (match, start = first) =>
    transactions.filter((t) => t.month >= start && t.month <= lastMonth && match(t));

  function kids() {
    const match = (t) => t.type === 'purchase' && t.cat === 'Kids' && t.card === 1;
    const rows = recent(match);
    const spend = sum(rows);
    // Round the two displayed estimates separately so the difference reconciles.
    const [current, alternative] = kidsRates.map((rate) => Math.round((spend * rate) / 100));
    const n = rows.length;
    return {
      title: 'Rewards on kids’ expenses',
      desc: 'Compare ' + n + ' Amex Gold ' + (n === 1 ? 'purchase' : 'purchases') + ' with Citi',
      val: Math.max(0, alternative - current),
      impact: 'est. / yr',
      type: 'Card rewards',
      icon: 'CreditCard',
      tone: '#00766a',
      tint: '#dff4ee',
      match,
      rows,
      date: yearLabel,
      rates: kidsRates,
      headline: 'Could Citi earn more on kids’ expenses?',
      caption: 'Estimated extra rewards over 12 months',
      copy:
        amount(spend) +
        ' in kids’ expenses went on Sara’s Amex Gold. Here’s how ' +
        (n === 1 ? 'that purchase compares' : 'those same ' + n + ' purchases compare') +
        ' on Mike’s Citi Double Cash.',
      explain:
        'The example values each Amex point at 1¢ and assumes eligible purchases, full payment, access to both cards and no extra fees. Actual rewards can vary.',
      available: n > 0,
    };
  }

  function subscriptions(service) {
    const netflix = service === 'Netflix';
    const match = (t) =>
      t.type === 'purchase' &&
      t.rec &&
      (netflix ? t.merchant === service : t.merchant.startsWith('Spotify '));
    const rows = recent(match, lastMonth);
    const separateCards = new Set(rows.map((t) => t.card)).size === 2;
    const hasPlan = (plan) => rows.some((t) => t.merchant.endsWith(plan));
    const available =
      rows.length === 2 && separateCards && (netflix || (hasPlan('Family') && hasPlan('Individual')));
    const smaller = available ? Math.min(...rows.map((t) => t.amt)) : 0;
    const val = smaller * 12;
    const title = netflix ? 'Two Netflix charges' : 'Two Spotify plans';
    return {
      title: available ? title : service + ' charges',
      desc: !available
        ? 'No overlap confirmed'
        : netflix
          ? 'Billed to two different cards'
          : 'A family plan and an individual plan overlap',
      val,
      impact: 'possible / yr',
      type: netflix ? 'Possible duplicate' : 'Possible overlap',
      icon: netflix ? 'Clapperboard' : 'Music2',
      tone: netflix ? '#b43656' : '#6653b4',
      tint: netflix ? '#fee9eb' : '#f0edff',
      match,
      rows,
      date: mLabel(lastMonth),
      available,
      headline: netflix ? 'Do you need both Netflix plans?' : 'Are both Spotify plans still in use?',
      caption: 'Potential annual savings',
      copy: netflix
        ? 'Two cards paid Netflix in ' +
          mm(lastMonth) +
          '. The charges could be for separate accounts. Check who uses each one before making any changes.'
        : 'The family and individual plans appeared on different cards this month. Check whether the family plan already covers the individual listener.',
      explain:
        'The smaller payment of ' +
        money(smaller) +
        ' multiplied by 12 gives ' +
        money(val) +
        '. This assumes the plan is unnecessary and prices stay the same.',
    };
  }

  function increase(merchant) {
    const car = merchant === 'GEICO Auto Insurance';
    const match = (t) => t.type === 'purchase' && t.rec && t.merchant === merchant;
    const rows = recent(match);
    const bills = new Map();
    for (const t of rows) {
      // A missing month or multiple charges make a monthly price ambiguous.
      bills.set(t.month, bills.has(t.month) ? null : t.amt);
    }
    const now = bills.get(lastMonth);
    let since = lastMonth;
    while (since > first && bills.get(since - 1) === now) since--;
    const before = bills.get(since - 1);
    const available = now > 0 && before > 0 && now > before;
    const delta = available ? now - before : 0;
    const item = car ? 'Car insurance' : 'Daycare tuition';
    const rate = amount(delta);
    // The chart shows one continuous step. Never plot missing months as free.
    const showChart =
      available &&
      bills.size === lastMonth - first + 1 &&
      [...bills].every(([month, bill]) => bill === (month < since ? before : now));
    return {
      title: available ? item + ' went up' : item,
      desc: !available
        ? 'No increase confirmed'
        : car
          ? 'GEICO raised your monthly bill from ' + amount(before) + ' to ' + amount(now)
          : 'The most recent increase was ' + rate + ' a month',
      val: delta * 12,
      impact: 'more / yr',
      type: 'Price increase',
      icon: car ? 'CarFront' : 'Baby',
      tone: car ? '#a85c0c' : '#217299',
      tint: car ? '#fff0d8' : '#e4f1fb',
      match,
      rows,
      date: yearLabel,
      available,
      showChart,
      headline: (car ? 'Your auto premium rose in ' : 'Daycare went up in ') + mm(since),
      caption: 'Annualized cost increase',
      copy: car
        ? 'GEICO increased the monthly premium by ' +
          rate +
          '. Check the renewal notice for changes in coverage or discounts.'
        : 'Little Sprouts raised the monthly rate by ' +
          rate +
          '. Compare the ' +
          mm(since) +
          ' invoice with the prior tuition agreement.',
      explain:
        'The latest monthly change of ' +
        money(delta) +
        ' adds ' +
        money(delta * 12) +
        ' over a full year at the current rate. Any savings depend on the price you can arrange.',
    };
  }

  // Stable positions are shared by the links, filters, price plot and review state.
  return [
    kids(),
    subscriptions('Netflix'),
    increase('GEICO Auto Insurance'),
    subscriptions('Spotify'),
    increase('Little Sprouts Daycare'),
  ];
}

function evidence(i) {
  return issues[i].rows;
}

function detail(i) {
  const o = issues[i],
    rows = evidence(i),
    n = rows.length;
  const badge =
    '<div class="row"><span class="tag" style="background:' +
    o.tint +
    ';color:' +
    o.tone +
    '">' +
    o.type +
    '</span><span class="meta">' +
    o.date +
    '</span></div>';
  const charges = n
    ? act('evidence:' + i, 'View ' + n + (n === 1 ? ' charge' : ' charges'), i === 0 ? 'control' : 'cta')
    : '';
  const review = act(
    'review:' + i,
    icon(reviewed.has(i) ? 'RotateCcw' : 'Check', 16) +
      (reviewed.has(i) ? 'Undo review' : 'Mark reviewed'),
    'link',
  );
  const terms =
    i === 0 && o.available ? act('why', icon('Sparkles', 17) + 'Check Citi terms', 'cta') : '';
  const controls = '<div class="cluster choice">' + terms + charges + review + '</div>';
  if (!o.available) {
    return (
      badge +
      '<h2 class="detailTitle">' +
      o.title +
      '</h2>' +
      '<p class="copy">The available charges don’t establish a comparison for this period.</p>' +
      controls
    );
  }
  return (
    badge +
    '<h2 class="detailTitle">' +
    o.headline +
    '</h2>' +
    '<div class="number">' +
    money(o.val) +
    '</div><div class="small">' +
    o.caption +
    '</div>' +
    '<p class="copy">' +
    o.copy +
    '</p>' +
    (o.showChart === false ? '' : opportunityPlot(i, rows)) +
    '<div class="fine">' +
    icon('Info', 16) +
    '<span>' +
    o.explain +
    '</span></div>' +
    controls
  );
}
