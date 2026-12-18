'use strict';

// Run with node tests/validate_opportunities.js. No browser, API keys or npm packages.
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..');
const demo = JSON.parse(
  execFileSync(
    process.env.PYTHON || 'python',
    ['-c', 'import json; from app.household import load_demo; print(json.dumps(load_demo()))'],
    { cwd: root, encoding: 'utf8' },
  ),
);
const transactions = demo.entries
  .map(([date, merchant, amt, cat, sub, card, rec, type]) => ({
    date,
    merchant,
    amt,
    cat,
    sub,
    card,
    rec,
    type,
    month: (Number(date.slice(0, 4)) - 2024) * 12 + Number(date.slice(5, 7)) - 12,
  }))
  .reverse();

const sum = (rows) => rows.reduce((total, row) => total + row.amt, 0);
const mockUI = {
  sum,
  mm: (month) => String(month),
  mLabel: (month) => String(month),
  label: (month) => String(month),
  money: (cents) => String(cents),
  reviewed: new Set(),
  act: (action, content) => action + ' ' + content,
  icon: () => '',
  opportunityPlot: () => 'plot',
};
vm.runInNewContext(fs.readFileSync(path.join(root, 'app/client/findings.js'), 'utf8'), mockUI);
const { buildFindings, detail, evidence } = mockUI;
const issues = (mockUI.issues = buildFindings(transactions));
assert.equal(issues.length, 5);
assert.deepEqual(
  Array.from(issues, (o) => o.val),
  [24094, 21588, 27600, 15588, 90000],
);
assert.deepEqual(
  Array.from(issues, (o) => o.rows.length),
  [24, 2, 12, 2, 12],
);
assert.equal(sum(evidence(0)), 2409400);
for (const [i, issue] of issues.entries()) {
  const firstMonth = [1, 3].includes(i) ? 23 : 12;
  const expected = transactions.filter((t) => t.month >= firstMonth && issue.match(t));
  assert.deepEqual(evidence(i), expected);
  assert.ok(issue.available);
  assert.ok(detail(i).includes('View ' + expected.length + ' charges'));
  assert.ok(detail(i).includes('plot'));
  assert.equal(detail(i).includes('Check Citi terms'), i === 0);
}

// Changing the data or reward rates must change the finding, even for the demo.
assert.equal(buildFindings(transactions, [1, 3])[0].val, 48188);
const newBill = transactions.map((t) =>
  t.merchant === 'Netflix' && t.card === 3 ? { ...t, amt: 1500 } : t,
);
assert.equal(buildFindings(newBill)[1].val, 18000);
const cheaper = transactions.map((t) =>
  t.merchant === 'GEICO Auto Insurance' && t.month === 23 ? { ...t, amt: 21000 } : t,
);
assert.equal(buildFindings(cheaper)[2].available, false);
const oneCard = transactions.map((t) => ({ ...t, card: 1 }));
assert.equal(buildFindings(oneCard)[1].available, false);
assert.equal(buildFindings(oneCard)[3].available, false);

// Missing a bill cannot count as a zero price. A gap before a valid change
// should suppress the continuous chart, but still allow the comparison.
const currentOnly = transactions.filter((t) => t.month === 23);
mockUI.issues = buildFindings(currentOnly);
assert.equal(mockUI.issues[2].val, 0);
assert.equal(mockUI.issues[4].val, 0);
assert.ok(!detail(2).includes('plot'));
const gap = buildFindings(transactions.filter((t) => t.month !== 13));
assert.equal(gap[2].val, 27600);
assert.equal(gap[2].showChart, false);
assert.ok(buildFindings([]).every((o) => !o.available && o.val === 0));
console.log('Opportunity checks passed for all five findings and missing or changed charges.');
