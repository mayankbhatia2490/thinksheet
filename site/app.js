// ThinkSheet public site: 3-question demo + interest form. Nothing here stores or sends any answer or personal data.
const LABEL = {'Number Galaxy': 'Numbers', 'Detective Island': 'Logic', 'Word Castle': 'Words', 'Picture Park': 'Pictures'};
const $ = s => document.querySelector(s);
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
let bank = [], band = '6-7', set = [], i = 0, score = [];

const pick = (w, lv) => { const p = bank.filter(q => q.world === w && q.level === lv); return p[Math.floor(Math.random() * p.length)]; };
// Ages 4-5 get picture puzzles (Level 0) in place of Logic, which needs picture answers the demo cannot show.
const plan = b => b === '4-5' ? [['Number Galaxy', 0], ['Picture Park', 0], ['Word Castle', 0]] : b === '6-7' ? [['Number Galaxy', 1], ['Detective Island', 1], ['Word Castle', 1]] : [['Number Galaxy', 2], ['Detective Island', 2], ['Word Castle', 3]];

function newSet() {
  set = plan(band).map(([w, lv]) => pick(w, lv)).filter(Boolean); i = 0; score = []; draw();
}

function draw() {
  const box = $('#demo'); box.replaceChildren();
  const tabs = el('div', 'tabs'); tabs.append(el('span', '', 'Age:'));
  for (const b of ['4-5', '6-7', '8-10']) { const x = el('button', '', b.replace('-', '–')); x.type = 'button'; x.setAttribute('aria-pressed', b === band); x.onclick = () => { band = b; newSet(); }; tabs.append(x); }
  box.append(tabs);
  if (i >= set.length) return finish(box);
  const q = set[i], dots = el('div', 'dots'); dots.setAttribute('aria-hidden', 'true');
  set.forEach((_, k) => dots.append(el('i', k < i ? (score[k] ? 'ok' : 'no') : k === i ? 'now' : '')));
  const meta = el('p', 'meta', `Puzzle ${i + 1} of ${set.length}: ${LABEL[q.world]}`);
  const h = el('h2', 'q', q.text); h.id = 'qtext';
  const ul = el('ul', 'opts'); ul.setAttribute('aria-labelledby', 'qtext');
  const fb = el('div'); fb.setAttribute('aria-live', 'polite');
  q.opts.forEach((o, k) => {
    const li = el('li'), b = el('button', 'opt', o); b.type = 'button';
    b.onclick = () => {
      const ok = k === q.ans; score[i] = ok;
      ul.querySelectorAll('button').forEach((x, m) => { x.disabled = true; if (m === q.ans) x.classList.add('right'); else if (m === k) x.classList.add('wrong'); });
      const f = el('div', 'fb'); f.append(el('strong', '', ok ? 'Yes, that is right.' : 'Not quite. The answer is "' + q.opts[q.ans] + '".'), el('p', '', q.why));
      const n = el('button', 'btn', i + 1 < set.length ? 'Next puzzle' : 'See result'); n.type = 'button'; n.style.marginTop = '.8rem'; n.onclick = () => { i++; draw(); };
      f.append(n); fb.replaceChildren(f); n.focus();
    };
    li.append(b); ul.append(li);
  });
  if (q.img) { const im = el('img', 'pic'); im.src = q.img; im.alt = 'Picture for this puzzle'; box.append(dots, meta, h, im, ul, fb); }
  else box.append(dots, meta, h, ul, fb);
  if (band === '4-5') box.append(el('p', 'hint', 'For ages 4 to 5, a grown-up reads the puzzle aloud.'));
}

function finish(box) {
  const n = score.filter(Boolean).length, d = el('div', 'done');
  d.append(el('div', 'big', `${n} of ${set.length} right`),
    el('p', '', n === set.length ? 'All three. In the full app, a missed puzzle comes back later with new numbers, so a child cannot just remember the old answer.' : 'In the full app, the ones you missed come back on another day with new numbers. That is the second chance round.'));
  const row = el('div', 'row'), again = el('button', 'btn alt', 'Try three more'), join = el('a', 'btn', 'Get early access');
  again.type = 'button'; again.onclick = newSet; join.href = '#join'; row.append(again, join); d.append(row);
  // Feedback: one tap, no name or email. Sent only if FORM_ENDPOINT is set; otherwise it says nothing was saved.
  const q = el('p', 'note', 'How were these puzzles for your child?'), fr = el('div', 'row'), thanks = el('p', 'note', '');
  thanks.setAttribute('role', 'status');
  [['easy', 'Too easy'], ['right', 'Just right'], ['hard', 'Too hard']].forEach(([v, t]) => {
    const b = el('button', 'btn alt', t); b.type = 'button';
    b.onclick = async () => {
      fr.querySelectorAll('button').forEach(x => x.disabled = true);
      if (!window.FORM_ENDPOINT) { thanks.textContent = 'Thank you. Feedback is not switched on yet, so nothing was saved.'; return; }
      try {
        if (!(await send('ThinkSheet demo feedback', {feedback: v, band, right: n, of: set.length}))) throw 0; thanks.textContent = 'Thank you. That helps us set the right level.';
      } catch { thanks.textContent = 'That did not go through. Please try again later.'; fr.querySelectorAll('button').forEach(x => x.disabled = false); }
    };
    fr.append(b);
  });
  d.append(q, fr, thanks); box.append(d);
}

fetch('demo.json').then(r => r.json()).then(d => { bank = d; newSet(); })
  .catch(() => { $('#demo').replaceChildren(el('p', 'note', 'The demo could not load. Reload the page and try again.')); });

// Sends one message to the form service in config.js; true only if the service says it accepted it.
async function send(subject, data) {
  const r = await fetch(window.FORM_ENDPOINT, {method: 'POST', headers: {'Content-Type': 'application/json', Accept: 'application/json'}, body: JSON.stringify({access_key: window.FORM_KEY, subject, ...data})});
  return r.ok && (await r.json()).success === true;
}

// Interest form. Sends nothing until FORM_ENDPOINT is set in config.js.
const form = $('#join-form'), msg = $('#joinmsg');
form.addEventListener('submit', async e => {
  e.preventDefault();
  const em = form.email.value.trim();
  if (!/^\S+@\S+\.\S+$/.test(em)) { msg.textContent = 'Please enter a valid email address.'; form.email.focus(); return; }
  if (!form.consent.checked) { msg.textContent = 'Please confirm you are the parent or guardian.'; form.consent.focus(); return; }
  if (!window.FORM_ENDPOINT) { msg.textContent = 'Sign-up is not open yet, so nothing was saved. Please check back soon.'; return; }
  try {
    if (!(await send('ThinkSheet early access sign-up', {email: em, band: form.band.value}))) throw 0; form.reset(); msg.textContent = 'Thank you. We will email you when it opens.';
  } catch { msg.textContent = 'That did not go through. Please try again in a minute.'; }
});
