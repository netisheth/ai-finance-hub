'use strict';

let publicDemo = null,
  fromReview = false,
  draft = '',
  conversation = [],
  waiting = null;
const commonQuestions = [
  'Which card has no foreign transaction fee?',
  'Which card covers rental car damage, and is it primary?',
  'Which card earns more on groceries?',
];
const scopedQuestions = [
  [
    commonQuestions[1],
    'When might trip delay coverage apply?',
    'What if I paid for part of the fare with points?',
  ],
  [
    'Do warehouse clubs count as supermarkets for Amex Gold?',
    'What credits offset my annual fee?',
    'Does unused Uber Cash roll over?',
  ],
  [
    'How does Citi Double Cash earn 2%?',
    'What trip delay coverage does the Citi Double Cash have?',
    commonQuestions[0],
  ],
  [
    'Do I have to activate each quarter?',
    "I forgot to activate Discover's 5% categories until mid-quarter. Do my earlier purchases earn 5%?",
    'What’s my current rewards balance?',
  ],
];
function suggestions() {
  if (publicDemo) return publicDemo.suggestions[selected + 1];
  return selected < 0 ? commonQuestions : scopedQuestions[selected];
}
function chooseCard(i) {
  selected = i;
  fromReview = false;
  draw();
  spot('#qa');
}
function token() {
  return Array.from(crypto.getRandomValues(new Uint32Array(4)), (n) =>
    n.toString(16).padStart(8, '0'),
  ).join('');
}
function startQuestion(text) {
  if (!text.trim() || waiting) return;
  const id = token();
  const example = publicDemo && suggestions().includes(text.trim());
  waiting = id;
  draft = '';
  conversation.push({ id, text: text.trim(), scope: selected, example });
  if (publicDemo && conversation.length > 12) conversation.shift();
  dispatchQuestion({ id, question: text.trim(), scope: selected });
}
function clearChat() {
  if (waiting) return;
  conversation = [];
  draft = '';
  fromReview = false;
  dispatchQuestion({ id: token(), clear: true });
  repaintChat();
}
function receiveReply(reply) {
  if (!waiting || reply.id !== waiting) return;
  const item = conversation.find((t) => t.id === reply.id);
  if (item) item.reply = reply;
  if (publicDemo) publicDemo.remaining = reply.remaining;
  waiting = null;
  if (current === 3) repaintChat();
}
function repaintChat() {
  const panel = $('#qa');
  if (!panel) return;
  const editing = document.activeElement === $('#freeAsk');
  panel.innerHTML = chatBody();
  restoreChat();
  if (editing && innerWidth > 820) $('#freeAsk')?.focus({ preventScroll: true });
}
function sendMessage(text) {
  if (!text.trim() || waiting) return;
  startQuestion(text);
  repaintChat();
  spot('#qa');
}
function retrievalTable(reply) {
  if (reply.mode === 'example') return '';
  const rows = reply.sources
    .map(
      (s) =>
        '<tr><td>' +
        Number(s.n) +
        '</td><td>' +
        safe(s.card) +
        '<small>' +
        safe(s.title) +
        ' · p. ' +
        safe(s.page) +
        '</small></td><td>' +
        Number(s.score).toFixed(2) +
        '</td><td>' +
        (s.cited ? 'Yes' : 'No') +
        '</td></tr>',
    )
    .join('');
  return (
    '<h3>Retrieved passages</h3><p class="meta">Search scope · ' +
    safe(reply.card || 'All four cards') +
    '</p><table><thead><tr><th>#</th><th>Document</th><th>Score</th><th>Cited</th></tr></thead><tbody>' +
    rows +
    '</tbody></table>'
  );
}
function citationView(reply, idx) {
  const cited = reply.sources.filter((s) => s.cited);
  if (!cited.length) return '';
  const quotes = cited
    .map(
      (s) =>
        '<div class="ref" tabindex="-1" id="ref-' +
        idx +
        '-' +
        Number(s.n) +
        '"><b>[' +
        Number(s.n) +
        '] ' +
        safe(s.card) +
        ' · ' +
        safe(s.title) +
        (s.page == null ? '' : ', p. ' + safe(s.page)) +
        '</b><blockquote>' +
        safe(s.quote) +
        '</blockquote></div>',
    )
    .join('');
  return (
    '<details class="source" id="source-' +
    idx +
    '"><summary>' +
    icon('BookOpen', 16) +
    '<span>View sources</span><small>' +
    cited.length +
    ' cited</small>' +
    icon('ChevronDown', 16) +
    '</summary>' +
    quotes +
    retrievalTable(reply) +
    '</details>'
  );
}
function replyBody(reply, idx) {
  if (!reply)
    return (
      '<div role="status" class="row loadingAnswer">' +
      icon('Clock3', 16) +
      (conversation[idx].example ? 'Opening saved example…' : 'Searching the issuer documents…') +
      '</div>'
    );
  if (reply.mode === 'notice')
    return '<p class="declined">' + safe(reply.notice) + '</p>';
  if (reply.error)
    return (
      '<div role="alert" class="chatError"><b>Chat unavailable</b><p>' +
      safe(reply.error) +
      '</p>' +
      act('retry:' + idx, 'Try again') +
      '</div>'
    );
  if (reply.refusal)
    return (
      '<div class="declined"><b>' + safe(reply.refusal) + '</b><p>' + safe(reply.reason) + '</p></div>'
    );
  // Escape all model output and issuer text before inserting our citation buttons.
  const text = safe(reply.answer)
    .replace(/\[(\d+)\]/g, (_, id) =>
      act(
        'source:' + idx + '-' + Number(id),
        '[' + Number(id) + ']',
        'cite',
        'View source ' + Number(id),
      ),
    )
    .replace(/\*\*([^*\n]+)\*\*/g, '<strong>$1</strong>');
  return '<p class="responseCopy">' + text + '</p>' + citationView(reply, idx);
}
function historyHTML() {
  return conversation
    .map(
      ({ text, scope, reply }, idx) =>
        '<article class="exchange"><div class="userText">' +
        safe(text) +
        '</div><div class="reply"><b class="meta row">' +
        icon('Sparkles', 15) +
        ' ' +
        (scope < 0 ? 'All 4 cards' : cardNames[scope]) +
        (reply?.mode === 'example' ? ' · Saved example · Dec 2026' : reply?.mode === 'live' ? ' · Live' : '') +
        '</b>' +
        replyBody(reply, idx) +
        '</div></article>',
    )
    .join('');
}
function revealCitation(key) {
  const [i] = key.split('-');
  const section = $('#source-' + i);
  if (!section) return;
  section.open = true;
  const ref = $('#ref-' + key) || section;
  ref.scrollIntoView({ block: 'nearest' });
  ref.focus({ preventScroll: true });
}
function restoreChat() {
  const log = $('#history');
  if (log?.lastElementChild)
    log.scrollTop += log.lastElementChild.getBoundingClientRect().top - log.getBoundingClientRect().top;
}
function questionComposer() {
  if (publicDemo && (!publicDemo.live || !publicDemo.remaining)) return '';
  const limits = publicDemo ? 'maxlength="300" aria-describedby="privacyNote"' : 'maxlength="1800"';
  return (
    '<form id="composer"><textarea id="freeAsk" rows="2" ' + limits +
    ' placeholder="Ask about rewards, fees or coverage…" aria-label="Ask a question about your cards">' +
    safe(draft) +
    '</textarea><button class="cta" id="send" type="submit" ' +
    (!waiting && draft.trim() ? '' : 'disabled') +
    '>Send</button></form>' +
    (publicDemo
      ? '<p class="meta demoFlag" id="privacyNote">Live questions go to external AI services. Leave out personal and account details.</p>'
      : '')
  );
}
function questionOptions() {
  if (waiting)
    return conversation.at(-1).example
      ? ''
      : '<p class="meta waitNote">Waiting for the card assistant. Provider limits may delay a reply.</p>';
  const qs =
    '<div class="suggestions">' +
    suggestions()
      .map((q, i) => act('question:' + i, safe(q), 'suggestion'))
      .join('') +
    '</div>';
  const clear = act('clearChat', icon('RotateCcw', 15) + 'Clear chat');
  if (publicDemo)
    return (
      '<div class="starterTitle meta chatActions cluster"><b>Saved examples</b>' +
      (conversation.length ? clear : '') +
      '</div>' +
      qs
    );
  return conversation.length
    ? '<div class="chatActions cluster"><details class="moreQs"><summary>Suggested questions</summary>' +
        qs + '</details>' + clear + '</div>'
    : '<div class="starterTitle meta">Try a question</div>' + qs;
}
function questionStatus() {
  if (!publicDemo) return 'Answers from issuer terms, with page citations';
  const { live, remaining } = publicDemo;
  if (!live) return 'Choose a saved example from the December 2026 card terms.';
  if (!remaining) return 'No live questions left this session. Saved examples are still available.';
  return remaining + (remaining === 1 ? ' live question' : ' live questions') +
    ' left this session · Unlimited saved examples';
}
function chatBody() {
  const scope = sel(
    'Ask about',
    [
      [-1, 'All 4 cards'],
      ...cardNames.map((n, i) => [
        i,
        innerWidth <= 570 ? ['Chase', 'Amex Gold', 'Citi', 'Discover'][i] : n,
      ]),
    ],
    selected,
    'scope',
  );
  return (
    '<div class="titlebar"><div><h2 class="row">' +
    icon('Sparkles', 22) +
    'Ask my cards</h2><div class="meta demoFlag">' + questionStatus() + '</div></div>' +
    scope +
    '</div>' +
    '<div id="history" role="log" aria-label="Chat history" aria-live="polite" tabindex="0">' +
    historyHTML() +
    '</div>' +
    questionComposer() +
    questionOptions() +
    (fromReview
      ? act('issue:0', 'Back to comparison', 'link returnLink')
      : selected >= 0
        ? act('cardtx:' + selected, 'View ' + mm(mo) + ' charges', 'link returnLink')
        : '')
  );
}
function annualRewards() {
  return estimatesByCard;
}

function compareWallet() {
  const stats = annualRewards(),
    max = Math.max(...stats.map((c) => c.rewards));
  return (
    '<section class="panel rewardChart"><div class="titlebar"><h2>Rewards vs. annual fees</h2>' +
    details('rewards') +
    '</div><div class="meta">Estimated value · Dec 2025 – Nov 2026</div><div class="spread legendR"><div class="row meta">' +
    dots('#0b897a') +
    'Rewards ' +
    dots('#e5a349') +
    'Fees</div><b class="meta">After fees</b></div><div class="rewardRows">' +
    stats
      .map(
        ({ i, fee, rewards, net }) =>
          '<button data-act="explain:' +
          i +
          '" class="rewardRow"><span class="spread"><span class="row">' +
          mini(i) +
          abbr[i] +
          '</span><b class="money">' +
          money(net, true) +
          '</b></span><span class="pairStrip"><i style="width:' +
          (rewards / max) * 100 +
          '%"></i><i style="width:' +
          (fee / max) * 100 +
          '%"></i></span><span class="meta">' +
          money(rewards, true) +
          ' rewards · ' +
          money(fee, true) +
          ' annual fee</span></button>',
      )
      .join('') +
    '</div>' +
    '<details class="benefits"><summary>Compare card benefits ' +
    icon('ChevronDown', 17) +
    '</summary><p class="meta benefitNote">Highlights only. Ask to check conditions and limits in the saved terms.</p>' +
    [
      'Primary rental coverage',
      '4× at eligible U.S. supermarkets',
      '1% when buying, 1% when paying',
      '5% in activated bonus categories',
    ]
      .map(
        (b, i) =>
          '<div class="benefitRow">' +
          mini(i) +
          '<span><b>' +
          abbr[i] +
          '</b><small>' +
          b +
          '</small></span>' +
          act('benefit:' + i, 'Ask', 'link', 'Ask about ' + abbr[i] + ' benefits') +
          '</div>',
      )
      .join('') +
    '</details></section>'
  );
}
const modelNotes = [
  '3× on dining, 2× on travel and 1× elsewhere. No booking portal or online grocery bonuses.',
  '4× on dining and eligible supermarkets, 3× on airfare and 1× elsewhere. The sample spending stays below the yearly caps.',
  '1% on purchases and 1% when paid. The demo assumes the full purchase balance is paid.',
  '1% base rate. Rotating bonuses are excluded because activation history is unavailable.',
];
function estimates(i) {
  const a = annualRewards()[i];
  popup(
    i === undefined ? 'How rewards are estimated' : cardNames[i],
    '<p class="copy">Dec 2025 – Nov 2026 · Sample purchases less refunds. Points are valued at 1¢ each. Annual fees come from the demo transactions. Credits and other benefits are excluded.</p>' +
      (a
        ? [
            ['Estimated rewards', a.rewards],
            ['Annual fee', a.fee],
            ['After fees', a.net],
          ]
            .map(
              ([k, v]) => '<div class="spread fact"><span>' + k + '</span><b>' + money(v) + '</b></div>',
            )
            .join('')
        : '') +
      modelNotes
        .map((n, j) => (!a || j === i ? '<p class="copy"><b>' + abbr[j] + '</b> · ' + n + '</p>' : ''))
        .join('') +
      (a ? act('yearcard:' + i, 'See 12 months of charges', 'control') : ''),
  );
}
function wallet() {
  const rows = tx.filter((t) => t.month === mo);
  const cards = cardNames
    .map(
      (n, i) =>
        '<div class="deckCard ' +
        (i === selected ? 'selected' : '') +
        '">' +
        plastic(i) +
        '<button data-act="card:' +
        i +
        '" class="deckLabel"><strong>' +
        n +
        '</strong><span class="row"><span class="money">' +
        money(sum(rows.filter((r) => r.card === i))) +
        '</span><span class="meta">spent</span></span></button></div>',
    )
    .join('');
  return (
    title('My wallet', monthPicker()) +
    '<div class="walletContent"><div class="deck">' +
    cards +
    '</div><div class="walletGrid"><section class="panel questions" id="qa">' +
    chatBody() +
    '</section>' +
    compareWallet() +
    '</div></div>'
  );
}
document.addEventListener('input', (e) => {
  if (e.target.id === 'freeAsk') {
    draft = e.target.value;
    $('#send').disabled = !!waiting || !draft.trim();
  }
});
document.addEventListener('keydown', (e) => {
  if (e.target.id === 'freeAsk' && e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    sendMessage(e.target.value);
  }
});
document.addEventListener('submit', (e) => {
  if (e.target.id === 'composer') {
    e.preventDefault();
    sendMessage($('#freeAsk').value);
  }
});
