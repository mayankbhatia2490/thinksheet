"""Local practice app: python server.py  ->  http://localhost:8000
Serves generated sheets one question at a time, marks answers, and stores each child's progress in progress.db.
Add children on this laptop at http://localhost:8000 (name, age, 4-digit PIN)."""
import base64, hashlib, io, json, os, secrets, socket, sqlite3, sys, threading, time, traceback
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'generator'))
import make_sheets as ms
from reportlab.pdfgen import canvas
try: import pymupdf as fitz
except ImportError: import fitz

DB = os.environ.get('DB') or os.path.join(HERE, 'progress.db')
sessions, fails = {}, {}  # login token -> child name; name -> (wrong PINs, locked until)
CUTOFF = 1793445571  # sheets generated before the options were re-balanced no longer regenerate identically, so they are left out of the mistake list
SKILLS = ['Numerical Ability', 'Analytical Thinking', 'Visual', 'Verbal', 'Memory & Concentration', 'Mixed', 'Feelings & Friends']
cache = {}
# shortcut: one lock for all sheet building, so two sheets are never drawn at once; split per sheet if many families play together
sheet_lock, login_lock, setup_lock = threading.Lock(), threading.Lock(), threading.Lock()
ready = set()  # database files this process has already set up
GUESS_MS = 4000  # a wrong answer tapped faster than this was most likely a guess
LIMIT = {0: 45, 1: 30, 2: 40, 3: 60, 4: 75, 5: 90}  # seconds on the question clock: a nudge only, being quick earns nothing and running out costs nothing


def db():
    c = sqlite3.connect(DB)
    with setup_lock:
        if DB not in ready:
            c.execute('create table if not exists attempts(ts real, sid text, skill text, level int, num int, qi int, kind text, choice int, correct int, ms int)')
            try: c.execute('alter table attempts add column typed text')  # answer typed in (no options shown), null when he picked a/b/c/d
            except sqlite3.OperationalError: pass
            # attempts saved before logins existed belong to the first child, Viaansh
            try: c.execute("alter table attempts add column kid text not null default 'Viaansh' collate nocase")
            except sqlite3.OperationalError: pass
            try: c.execute('alter table attempts add column mode text')  # 'test' or null (practice)
            except sqlite3.OperationalError: pass
            try: c.execute('alter table attempts add column sig text')  # which question was answered, see same_question
            except sqlite3.OperationalError: pass
            c.execute('create table if not exists kids(name text primary key collate nocase, age int, salt blob, pin blob)')
            c.execute('create table if not exists settings(k text primary key, v text)')
            c.execute('create table if not exists starts(kid text collate nocase, skill text, level int, primary key(kid, skill))')  # parent quiz result: where a skill starts
            c.commit(); ready.add(DB)
    return c


def backup():
    """One copy of the database a day in backups/ beside it, so a damaged or deleted file costs at most a day."""
    folder = os.path.join(os.path.dirname(os.path.abspath(DB)), 'backups')
    f = os.path.join(folder, f'progress-{date.today()}.db')
    if os.path.exists(f): return
    try:
        os.makedirs(folder, exist_ok=True)
        part = f'{f}.{threading.get_ident()}.part'  # renamed only when complete, so a half copy never counts
        src, dst = db(), sqlite3.connect(part)
        src.backup(dst); src.close(); dst.close()
        os.replace(part, f)  # shortcut: one small file a day, never pruned; prune if the folder ever grows large
    except (OSError, sqlite3.Error): traceback.print_exc()  # a failed copy must not stop the child's answer


def levels(age): return [0, 1, 2, 3] if age <= 5 else [1, 2, 3] if age <= 7 else [3, 4, 5]  # which difficulty levels each age may open; 0 is the picture-first level for 4 and 5


def starts_of(name):
    c = db(); r = dict(c.execute('select skill,level from starts where kid=?', (name,)).fetchall()); c.close()
    return r


# Parent quiz: each answer is 0 (least) to its top number. Only the top answer lifts a skill, and only by one level.
QUIZ = {'reading': 3, 'counting': 3, 'patterns': 2, 'memory': 3, 'focus': 3}
LIFTS = {'Verbal': 'reading', 'Numerical Ability': 'counting', 'Analytical Thinking': 'patterns', 'Visual': 'patterns', 'Memory & Concentration': 'memory'}


def placement(age, answers):
    """A first guess from what the parent says. Parents tend to overrate, so: one level at most, only for the top answer,
    only from age 6, and a child who cannot yet read stays at the start. The usual 2-up / 2-down rule corrects it after that."""
    for k, top in QUIZ.items():
        if not (isinstance(answers.get(k), int) and 0 <= answers[k] <= top): raise ValueError('Answer every question.')
    lo = levels(age)[0]
    out = {sk: min(TOP.get(sk, 5), lo + (1 if age >= 6 and answers[k] == QUIZ[k] and answers['focus'] >= 1 else 0)) for sk, k in LIFTS.items()}
    out['Feelings & Friends'] = lo if lo <= TOP['Feelings & Friends'] else TOP['Feelings & Friends']
    if answers['reading'] == 0: out['Verbal'] = lo
    return out


def save_placement(name, age, answers):
    out = placement(age, answers); c = db()
    c.execute('delete from starts where kid=?', (name,))
    c.executemany('insert into starts values(?,?,?)', [(name, sk, lv) for sk, lv in out.items() if lv > levels(age)[0]])
    c.commit(); c.close()
    return out


JOURNEY = SKILLS[:5] + ['Feelings & Friends']  # 'Mixed' is left out: the journey already mixes the skills
TOP = {'Feelings & Friends': 3}


def skill_levels(sheets, age, start=None):
    """Where each skill stands. Only the first try at a sheet counts, so repeating one cannot raise a level.
    Two scores of 8+/10 in a row go up a level, two of 4 or less go down (never below the age's first level)."""
    lo = levels(age)[0]
    st = {sk: max(lo, min(TOP.get(sk, 5), (start or {}).get(sk, lo))) for sk in JOURNEY}  # the parent quiz may lift a start, never lower it
    out = {sk: {'skill': sk, 'level': st[sk], 'peak': st[sk], 'run': 0, 'scores': []} for sk in JOURNEY}
    seen = set()
    for s in sorted(sheets, key=lambda s: s['ts']):
        k, key = out.get(s['skill']), (s['skill'], s['level'], s['num'])
        if not k or key in seen: continue
        seen.add(key); score = round(10 * s['right'] / s['total'])
        if s['level'] > k['level'] and score >= 8: k['level'], k['run'] = s['level'], 0  # already proven higher in free practice
        if s['level'] == k['level']:
            k['scores'] = (k['scores'] + [score])[-3:]
            step = 1 if score >= 8 else -1 if score <= 4 else 0
            k['run'] = k['run'] + step if k['run'] * step > 0 else step
            if abs(k['run']) == 2:
                new = min(TOP.get(s['skill'], 5), max(lo, k['level'] + step))
                if new != k['level']: k['level'], k['scores'] = new, []
                k['run'] = 0
        k['peak'] = max(k['peak'], k['level'])
    return list(out.values())


def allowed(name, age, sk, lv):
    """The age's levels, plus any higher level the child has earned in that skill."""
    return sk in SKILLS and (lv in levels(age) or any(x['skill'] == sk and levels(age)[0] <= lv <= x['peak'] for x in progress(name, age)['skills']))


def family_code():
    """One long random code per installation. A device enters it once before it can even see the children's names."""
    c = db(); find = "select v from settings where k='family'"; row = c.execute(find).fetchone()
    if not row:  # written once; every later call only reads
        c.execute("insert or ignore into settings values('family', ?)", (''.join(secrets.choice('ABCDEFGHJKMNPQRSTUVWXYZ23456789') for _ in range(10)),))
        c.commit(); row = c.execute(find).fetchone()
    c.close()
    return row[0]


def device_token(): return hashlib.sha256(('device:' + family_code()).encode()).hexdigest()


def pin_hash(pin, salt): return hashlib.pbkdf2_hmac('sha256', pin.encode(), salt, 200_000)


def add_kid(name, age, pin):
    name = ' '.join(str(name).split()); age = int(age); pin = str(pin)
    if not 1 <= len(name) <= 20: raise ValueError('Name must be 1 to 20 letters.')
    if not 4 <= age <= 14: raise ValueError('Age must be 4 to 14.')
    if not (len(pin) == 4 and pin.isdigit()): raise ValueError('PIN must be 4 digits.')
    salt = os.urandom(16); c = db()
    try: c.execute('insert into kids values(?,?,?,?)', (name, age, salt, pin_hash(pin, salt))); c.commit()
    except sqlite3.IntegrityError: raise ValueError('That name is already added.')
    finally: c.close()


def enter_family(code):
    """Three wrong family codes lock code entry for a minute: the link is public and the code can be short."""
    # shortcut: one count for all visitors, so a stranger can hold up a new device; count per address if that happens
    with login_lock:
        n, until = fails.get(None, (0, 0))
        if time.time() < until: raise ValueError('Too many wrong codes. Wait a minute.')
        if str(code).upper().replace('-', '').replace(' ', '') != family_code():
            fails[None] = (0, time.time() + 60) if n >= 2 else (n + 1, 0)
            raise ValueError('That family code is not right.')
        fails.pop(None, None)


def login(name, pin):
    """Returns a session token, or raises. Five wrong PINs lock that name for a minute."""
    c = db(); row = c.execute('select name,salt,pin from kids where name=?', (str(name),)).fetchone(); c.close()
    if not row: raise ValueError('Unknown name.')
    with login_lock:  # counted one at a time, so guesses sent together cannot slip past the limit
        n, until = fails.get(row[0], (0, 0))
        if time.time() < until: raise ValueError('Too many wrong PINs. Wait a minute.')
        if not secrets.compare_digest(pin_hash(str(pin), row[1]), row[2]):
            fails[row[0]] = (0, time.time() + 60) if n >= 4 else (n + 1, 0)
            raise ValueError('Wrong PIN.')
        fails.pop(row[0], None)
    token = secrets.token_urlsafe(32); sessions[token] = row[0]
    return token


def profile(name):
    c = db(); row = c.execute('select name,age from kids where name=?', (name,)).fetchone(); c.close()
    return row


def png(draw, w, h):
    buf = io.BytesIO(); c = canvas.Canvas(buf, pagesize=(w, h)); draw(c); c.save()
    page = fitz.open(stream=buf.getvalue(), filetype='pdf')[0]
    ink = fitz.Rect()  # trim the blank space, so a small picture is not shrunk further on a phone
    for _, box in page.get_bboxlog(): ink |= fitz.Rect(box)
    clip = page.rect if ink.is_empty else (ink + (-4, -4, 4, 4)) & page.rect
    b = page.get_pixmap(dpi=144, clip=clip).tobytes('png')
    return 'data:image/png;base64,' + base64.b64encode(b).decode()


def opt_png(q, o):
    def d(c):
        c.setStrokeColorRGB(.74, .74, .74); c.rect(.5, .5, q.opt_w - 1, q.opt_h - 1)
        q.od(c, 2, 2, q.opt_w - 4, q.opt_h - 4, o)
    return png(d, q.opt_w, q.opt_h)


def sig(q):
    """Fingerprint of a question, so an answer can never be marked against a different question (e.g. after the generator was updated mid-sheet)."""
    return hashlib.md5(repr((q.text, [str(o) for o in q.opts], q.ans, getattr(q, 'flash', ''))).encode()).hexdigest()[:10]


def get_sheet(skill, num, lv):
    k = (skill, num, lv)
    with sheet_lock:
        if k not in cache:
            qs = ms.build(skill, num, lv)
            cache[k] = (qs, [card(q) for q in qs])
            if len(cache) > 30: cache.pop(next(iter(cache)))
        return cache[k]


def card(q):
    """What the browser is sent for one question."""
    return {'text': q.text, 'sig': sig(q), 'typein': bool(getattr(q, 'typein', False)),
            'flash': getattr(q, 'flash', None), 'secs': getattr(q, 'secs', 0),
            'fig': png(lambda c: q.fig(c, 0, 0, 515, q.fig_h), 515, q.fig_h) if q.fig else None,
            'opts': [{'img': opt_png(q, o)} if q.od else {'text': str(o)} for o in q.opts]}


def get_variant(skill, num, lv, qi, v):
    """A fresh question of the same kind as slot qi (v = 0 is the slot itself)."""
    if not v: return get_sheet(skill, num, lv)[0][qi], get_sheet(skill, num, lv)[1][qi]
    k = (skill, num, lv, qi, v)
    with sheet_lock:
        if k not in cache:
            q = ms.variant(skill, num, lv, qi, v); cache[k] = (q, card(q))
            if len(cache) > 30: cache.pop(next(iter(cache)))
        return cache[k]


RANKS = [(0, 'Rookie', '🐣'), (200, 'Explorer', '🧭'), (600, 'Thinker', '🧠'), (1500, 'Puzzle Pro', '🧩'), (3000, 'Brain Master', '🏆'), (6000, 'Genius', '👑')]


def xp_for(level, ok, typed=False):
    """Typed-in answers earn 1.5x, and a wrong try still earns 2 for having a go. Speed earns nothing."""
    return (10 + 5 * (level - 1)) * (3 if typed else 2) // 2 if ok else 2


def bonus(right, total): return 50 if right == total else 20 if right / total >= .7 else 0


def grade(right, total):
    p = 100 * right / total
    return next(g for lim, g in ((100, 'A+'), (90, 'A'), (80, 'B'), (70, 'C'), (0, 'D')) if p >= lim)


def history(kid):
    """Every answer, oldest first, and the first answer to each question. Only that first one earns points or counts as a result."""
    c = db(); rows = c.execute('select ts,sid,skill,level,num,qi,kind,choice,correct,ms,typed,mode,sig from attempts where kid=? order by ts', (kid,)).fetchall(); c.close()
    firsts = {}
    for r in rows: firsts.setdefault(r[2:6], r)  # skill, level, sheet number, question
    return rows, list(firsts.values())


def still_wrong(every):
    """Questions whose latest answer is wrong, oldest first. One right answer on a later try takes a question off."""
    last = {}
    for r in every:
        if r[0] > CUTOFF: last[r[2:6]] = r  # skill, level, sheet number, question
    return sorted((r for r in last.values() if not r[8]), key=lambda r: r[0])


# sheets whose questions were made harder on 17 Dec 2026, before answers stored `sig`
CHANGED = {'Analytical Thinking': (2, 3, 5), 'Mixed': (2, 3, 5), 'Numerical Ability': (5,), 'Visual': (2, 3)}


def same_question(r, q):
    """Is this saved answer about the question in that slot now? A generator change can put a different one there."""
    if r[12]: return r[12] == sig(q)
    return q.kind == r[6] and r[3] not in CHANGED.get(r[2], ())


def fixit(kid):
    """Up to 5 missed questions to try again, each as a new question of the same kind. Only ones from before today, so it is spaced out."""
    every = history(kid)[0]; midnight = datetime.combine(date.today(), datetime.min.time()).timestamp(); out = []
    for r in still_wrong(every):
        if r[0] >= midnight or len(out) == 5: break
        if same_question(r, get_sheet(r[2], r[4], r[3])[0][r[5]]):
            v = sum(x[2:6] == r[2:6] for x in every) - 1  # tries so far after the first answer, so every try gets new numbers
            out.append({**get_variant(r[2], r[4], r[3], r[5], v + 1)[1], 'skill': r[2], 'level': r[3], 'num': r[4], 'qi': r[5], 'v': v + 1})
    return out


def review(kid):
    """Plain-English evaluation of the first answers, plus the questions still wrong."""
    every, rows = history(kid)
    if len(rows) < 10:
        return {'insights': [{'icon': 'ℹ️', 'text': 'Finish a sheet or two and this page will show what to work on.'}], 'misses': []}
    L = 'abcd'; ins = []; wrong = [r for r in rows if not r[8]]; secs = lambda rs: sum(r[9] for r in rs) / len(rs) / 1000
    fast = [r for r in wrong if r[9] < GUESS_MS]
    if len(wrong) >= 4 and len(fast) / len(wrong) >= .4:
        ins.append({'icon': '⚡', 'text': f"{len(fast)} of {len(wrong)} wrong answers were tapped in under 4 seconds. They are probably answering before reading the whole question or looking at the picture. Ask them to read it twice, and say the answer out loud before tapping."})
    if len(wrong) >= 6:
        top = max(range(4), key=lambda k: sum(r[7] == k for r in wrong)); share = sum(r[7] == top for r in wrong) / len(wrong)
        if share >= .5: ins.append({'icon': '🎯', 'text': f"{round(100 * share)}% of the wrong answers are option {L[top]}). That looks like guessing a favourite letter rather than working it out."})
    for lv in range(0, 6):
        rs = [r for r in rows if r[3] == lv]
        if not rs: continue
        acc, t = round(100 * sum(r[8] for r in rs) / len(rs)), secs(rs)
        if len(rs) >= 10 and acc >= 90 and t <= 25 and lv < 5:
            ins.append({'icon': '🚀', 'text': f"Level {lv} is going easily: {acc}% right at about {round(t)}s a question. The journey raises each skill on its own after two strong sheets."})
        elif len(rs) >= 10 and acc < 60:
            ins.append({'icon': '🧗', 'text': f"Level {lv} is a stretch ({acc}% right). Good for learning: go through the mistakes below together before doing more."})
    hard_rows = [r for r in rows if r[3] >= 3]; ty = [r for r in hard_rows if r[10] is not None]; pk = [r for r in hard_rows if r[10] is None]
    if len(ty) >= 8 and len(pk) >= 8:
        at, ap = round(100 * sum(r[8] for r in ty) / len(ty)), round(100 * sum(r[8] for r in pk) / len(pk))
        if ap - at >= 15: ins.append({'icon': '🧮', 'text': f"Typing the answer (no options to guess from) gives {at}% right, against {ap}% when picking a, b, c or d. Some of the picked answers were lucky or came from eliminating options. The typed score is the true one."})
    kinds = {}
    for r in rows: k = kinds.setdefault(r[6], [0, 0, 0]); k[0] += r[8]; k[1] += 1; k[2] += r[9]
    weak = sorted(((v[0] / v[1], k, v) for k, v in kinds.items() if v[1] >= 3 and v[0] / v[1] < .6))[:4]
    if weak: ins.append({'icon': '📚', 'text': 'Needs practice: ' + ', '.join(f"{k} ({v[0]}/{v[1]})" for _, k, v in weak) + '.'})
    strong = [k for k, v in kinds.items() if v[1] >= 3 and v[0] / v[1] >= .9]
    if strong: ins.append({'icon': '💪', 'text': 'Strong at: ' + ', '.join(strong[:5]) + '.'})
    slow = sorted(((v[2] / v[1] / 1000, k) for k, v in kinds.items() if v[1] >= 2), reverse=True)[:2]
    if slow and slow[0][0] >= 40: ins.append({'icon': '🐢', 'text': 'Takes the longest on: ' + ', '.join(f"{k} (~{round(t)}s)" for t, k in slow) + '. Slow is fine if right; if wrong, the idea is probably new, so show one worked example.'})
    if len(rows) >= 30:
        a, b = rows[:len(rows) // 3], rows[-(len(rows) // 3):]; pa, pb = sum(r[8] for r in a) / len(a), sum(r[8] for r in b) / len(b)
        if pb - pa >= .1: ins.append({'icon': '📈', 'text': f"Improving: {round(100 * pa)}% right at the start, {round(100 * pb)}% lately."})
        elif pa - pb >= .1: ins.append({'icon': '📉', 'text': f"Accuracy has dipped from {round(100 * pa)}% to {round(100 * pb)}%. Check for tiredness or rushing."})
    if not ins: ins.append({'icon': '👍', 'text': 'Nothing worrying: keep going and check again after a few more sheets.'})
    misses = []
    for r in still_wrong(every)[::-1]:
        if len(misses) == 12: break
        qs, out = get_sheet(r[2], r[4], r[3]); q = qs[r[5]]
        if not same_question(r, q): continue
        misses.append({'skill': r[2], 'level': r[3], 'num': r[4], 'qi': r[5], 'kind': r[6], 'secs': round(r[9] / 1000), 'text': out[r[5]]['text'], 'fig': out[r[5]]['fig'],
                       'opts': out[r[5]]['opts'], 'choice': r[7], 'ans': q.ans, 'why': q.why, 'typein': out[r[5]]['typein'], 'typed': r[10], 'answer': str(q.opts[q.ans])})
    return {'insights': ins, 'misses': misses}


def progress(kid, age):
    rows, firsts = history(kid)
    sheets, runs, grid = {}, {}, {}
    for ts, sid, sk, lv, n, qi, kind, _, ok, ms, typed, mode, _ in firsts:
        s = sheets.setdefault((sk, lv, n), {'skill': sk, 'level': lv, 'num': n, 'right': 0, 'total': 0})
        s['right'] += ok; s['total'] += 1; s['ts'], s['mode'] = ts, mode or 'practice'
        g = grid.setdefault((sk, lv), {'skill': sk, 'level': lv, 'right': 0, 'n': 0, 'secs': 0, 'sheets': 0})
        g['right'] += ok; g['n'] += 1; g['secs'] += min(ms, 300_000) / 1000  # a tablet left open must not swamp the average
    done = sorted((s for s in sheets.values() if s['total'] >= 10), key=lambda s: -s['ts'])
    for s in done: grid[s['skill'], s['level']]['sheets'] += 1
    for r in rows: runs.setdefault((r[1], r[2], r[3], r[4]), {}).setdefault(r[5], r[8])  # one sitting at one sheet
    kinds = {}
    for r in firsts:
        k = kinds.setdefault(r[6], [0, 0]); k[0] += r[8]; k[1] += 1
    nxt = {}
    for s in done: nxt[f"{s['skill']}|{s['level']}"] = max(nxt.get(f"{s['skill']}|{s['level']}", 0), s['num'])
    days = {date.fromtimestamp(r[0]) for r in rows}; d = date.today(); streak = 0
    if d not in days: d -= timedelta(days=1)
    while d in days: streak += 1; d -= timedelta(days=1)
    tot = sum(r[8] for r in firsts)
    monday = datetime.combine(date.today() - timedelta(days=date.today().weekday()), datetime.min.time()).timestamp()
    wk = [r for r in rows if r[0] >= monday]
    # first answers only, so repeating a sheet cannot push a child up the board
    week = {'right': sum(r[8] for r in firsts if r[0] >= monday), 'answered': len(wk), 'days': len({date.fromtimestamp(r[0]) for r in wk})}
    stars = {}  # a better second go can add stars (never points)
    full = [((s['skill'], s['level'], s['num']), s['right'], s['total']) for s in done]
    full += [(k[1:], sum(got.values()), len(got)) for k, got in runs.items() if len(got) >= 10]
    for (sk, lv, n), right, total in full:
        k = f"{sk}|{lv}|{n}"
        stars[k] = max(stars.get(k, 0), 3 if right == total else 2 if right >= 7 else 1)
    today = sum(r[8] for r in firsts if date.fromtimestamp(r[0]) == date.today())
    best = run = 0; prev = None
    for day in sorted(days):
        run = run + 1 if prev and day - prev == timedelta(days=1) else 1
        prev = day; best = max(best, run)
    badges = [b for b, won in (('🎯 First sheet', done), ('📚 10 sheets', len(done) >= 10), ('🌟 Perfect 10', any(s['right'] == s['total'] for s in done)),
                               ('🔥 3 days in a row', best >= 3), ('🚀 7 days in a row', best >= 7), ('🏅 100 right answers', tot >= 100),
                               ('📝 Test star', any(s['mode'] == 'test' and s['right'] >= 8 for s in done))) if won]
    xp = sum(xp_for(r[3], r[8], r[10] is not None) for r in firsts) + sum(bonus(s['right'], s['total']) for s in done)
    i = max(k for k, r in enumerate(RANKS) if xp >= r[0]); last5 = done[:5]
    rank = {'name': RANKS[i][1], 'emoji': RANKS[i][2], 'xp': xp, 'from': RANKS[i][0],
            'to': RANKS[i + 1][0] if i + 1 < len(RANKS) else None, 'next': RANKS[i + 1][1] if i + 1 < len(RANKS) else None}
    skills = skill_levels(done, age, starts_of(kid))
    last = {s['skill']: s['ts'] for s in reversed(done)}  # done is newest first, so the newest time wins
    queue = sorted(JOURNEY, key=lambda k: last.get(k, 0))  # next stop = the skill not played for longest
    path = [3 if s['right'] == s['total'] else 2 if s['right'] >= 7 else 1 for s in reversed(done[:3])]
    return {'name': kid, 'stars': stars, 'today': today, 'week': week, 'badges': badges, 'levels': levels(age), 'streak': streak, 'xp': xp, 'rank': rank,
            'skills': skills, 'queue': queue, 'stop': len(done) + 1, 'path': path,
            'grade': grade(sum(s['right'] for s in last5), sum(s['total'] for s in last5)) if last5 else '-', 'sheets': len(done), 'accuracy': round(100 * tot / len(firsts)) if firsts else 0,
            'grid': [{**g, 'secs': round(g['secs'] / g['n'])} for g in grid.values()],
            'answered': len(rows), 'next': {k: v + 1 for k, v in nxt.items()},
            'kinds': sorted(({'kind': k, 'right': v[0], 'total': v[1]} for k, v in kinds.items()), key=lambda x: x['right'] / x['total']),
            'recent': [{'date': datetime.fromtimestamp(s['ts']).strftime('%d %b %H:%M'), 'skill': s['skill'], 'level': s['level'],
                        'num': s['num'], 'mode': s['mode'], 'score': f"{s['right']}/{s['total']}", 'grade': grade(s['right'], s['total'])} for s in done[:15]]}


def analysis(name, age):
    """One child's profile: how far the results can be trusted, and where each skill stands. First tries only."""
    every, firsts = history(name)
    now = {x['skill']: x for x in progress(name, age)['skills']}
    guesses = lambda rs: sum(not r[8] and r[9] < GUESS_MS for r in rs)
    pct = lambda rs: round(100 * sum(r[8] for r in rs) / len(rs)) if rs else None
    skills = []
    for sk in SKILLS:
        mine = [r for r in firsts if r[2] == sk]
        if not mine and sk not in JOURNEY: continue
        rs = mine[-20:]; p = pct(rs)
        verdict = ('Not enough answers yet' if len(rs) < 10 else 'Guessing: do one together' if guesses(rs) >= len(rs) / 5 else
                   'Strength' if p >= 80 else 'Needs help' if p < 50 else 'Growing')
        skills.append({'skill': sk, 'level': now[sk]['level'] if sk in now else None, 'sheets': now[sk]['scores'][-5:] if sk in now else [],
                       'answers': len(mine), 'pct': p, 'secs': round(sum(min(r[9], 300_000) for r in rs) / len(rs) / 1000) if rs else None,
                       'guesses': guesses(rs), 'verdict': verdict})
    recent = firsts[-60:]; g = guesses(recent)
    if len(firsts) < 30: trust = ('Too early to tell', f'Different questions answered so far: {len(firsts)}. About 30 are needed before the numbers mean much.')
    elif g >= .15 * len(recent): trust = ('Read with care', f'{g} of the last {len(recent)} answers were wrong taps in under {GUESS_MS // 1000} seconds, which looks like guessing.')
    else: trust = ('Fairly reliable', f'Quick wrong taps in the last {len(recent)} answers: {g}.')
    cut = time.time() - 7 * 86400
    new, old = [r for r in firsts if r[0] >= cut], [r for r in firsts if r[0] < cut]
    trend = f'Last 7 days: {pct(new)}% right ({len(new)} questions). Before that: {pct(old)}% ({len(old)}).' if len(new) >= 10 and len(old) >= 10 else None
    first = set(firsts); monday = lambda t: (lambda d: d - timedelta(days=d.weekday()))(datetime.fromtimestamp(t).date()); this = monday(time.time()); weeks = []
    for i in (3, 2, 1, 0):  # the last 4 weeks, Monday to Sunday; every answer counts as activity, first tries only as results
        s = this - timedelta(days=7 * i); mine = [r for r in every if monday(r[0]) == s]; fs = [r for r in mine if r in first]
        weeks.append({'start': s.strftime('%d %b'), 'days': len({datetime.fromtimestamp(r[0]).date() for r in mine}), 'sheets': len({r[1] for r in mine}), 'answers': len(mine), 'pct': pct(fs)})
    return {'name': name, 'age': age, 'verdict': trust[0], 'why': trust[1], 'repeats': len(every) - len(firsts), 'trend': trend, 'skills': skills, 'weeks': weeks,
            'last': datetime.fromtimestamp(every[-1][0]).strftime('%a %d %b, %H:%M') if every else None, 'fix': len(fixit(name))}


def board():
    """Every player, for every logged-in player. Ordered by this week's right answers: effort counts, not age."""
    c = db(); kids = c.execute('select name,age from kids').fetchall(); c.close()
    keys = ('name', 'week', 'badges', 'xp', 'rank', 'streak', 'sheets')
    return sorted(({k: p[k] for k in keys} for p in (progress(n, a) for n, a in kids)), key=lambda p: (-p['week']['right'], -p['xp']))


class H(BaseHTTPRequestHandler):
    timeout = 30  # drop connections that stall
    def send(self, body, ctype='application/json', code=200, cookie=None, family=None):
        b = body.encode() if isinstance(body, str) else body
        self.send_response(code); self.send_header('Content-Type', ctype + '; charset=utf-8')
        flags = '; HttpOnly; SameSite=Strict; Path=/' + ('; Secure' if self.headers.get('X-Forwarded-Proto') == 'https' else '')
        if cookie is not None: self.send_header('Set-Cookie', f'sid={cookie}{flags}')
        if family: self.send_header('Set-Cookie', f'fam={family}{flags}; Max-Age=31536000')
        self.send_header('Cache-Control', 'no-store'); self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

    def cookies(self):
        return dict(p.strip().split('=', 1) for p in self.headers.get('Cookie', '').split(';') if '=' in p)

    def token(self): return self.cookies().get('sid')

    def family(self):
        """This laptop, or a device that has entered the family code."""
        return self.parent() or secrets.compare_digest(self.cookies().get('fam', '').encode(), device_token().encode())

    def kid(self): return sessions.get(self.token()) if self.family() else None

    def parent(self):
        """True only for a browser on this laptop itself: the one place children can be added."""
        # a tunnel or proxy also connects from 127.0.0.1 and may pass any Host, so anything forwarded is never the parent
        if self.headers.get('X-Forwarded-For') or self.headers.get('Forwarded'): return False
        return self.client_address[0] == '127.0.0.1' and self.headers.get('Host', '').split(':')[0] in ('localhost', '127.0.0.1')

    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            if u.path == '/': return self.send(PAGE, 'text/html')
            if u.path == '/api/kids':
                if not self.family(): return self.send(json.dumps({'locked': True}))
                c = db(); names = [r[0] for r in c.execute('select name from kids order by age')]; c.close()
                return self.send(json.dumps({'kids': names, 'parent': self.parent(), 'code': family_code() if self.parent() else None}))
            if u.path == '/api/family-report':  # all children side by side: the laptop only, never over the public link
                if not self.parent(): return self.send(json.dumps({'error': 'Open this on the laptop itself.'}), code=403)
                c = db(); kids = c.execute('select name,age from kids order by age').fetchall(); c.close()
                return self.send(json.dumps([analysis(n, a) for n, a in kids]))
            if u.path not in ('/api/progress', '/api/review', '/api/sheet', '/api/board', '/api/profile', '/api/fixit'): return self.send('not found', 'text/plain', 404)
            kid = self.kid()
            if not kid: return self.send(json.dumps({'error': 'login'}), code=401)
            name, age = profile(kid)
            if u.path == '/api/progress': return self.send(json.dumps({**progress(name, age), 'fix': len(fixit(name))}))
            if u.path == '/api/fixit': return self.send(json.dumps({'questions': fixit(name)}))
            if u.path == '/api/profile': return self.send(json.dumps(analysis(name, age)))
            if u.path == '/api/review': return self.send(json.dumps(review(name)))
            if u.path == '/api/board': return self.send(json.dumps({'me': name, 'players': board()}))
            sk, n, lv = q['skill'], int(q['num']), int(q['level'])
            if not (1 <= n <= 9999 and allowed(name, age, sk, lv)): raise ValueError('That sheet is not open yet.')
            return self.send(json.dumps({'questions': get_sheet(sk, n, lv)[1], 'limit': LIMIT[lv]}))
        except ValueError as e: return self.send(json.dumps({'error': str(e)}), code=400)
        except Exception:
            traceback.print_exc()  # shown in the server window; the child only sees the short message
            return self.send(json.dumps({'error': 'Bad request.'}), code=400)

    def do_POST(self):
        try:
            origin = self.headers.get('Origin')
            if origin and urlparse(origin).netloc != self.headers.get('Host'): return self.send(json.dumps({'error': 'Wrong site.'}), code=403)
            d = json.loads(self.rfile.read(max(0, min(int(self.headers.get('Content-Length', 0)), 10_000))))
            if self.path == '/api/family':
                enter_family(d['code'])
                return self.send(json.dumps({'ok': True}), family=device_token())
            if not self.family(): return self.send(json.dumps({'error': 'login'}), code=401)
            if self.path == '/api/login': return self.send(json.dumps({'ok': True}), cookie=login(d['name'], d['pin']))
            if self.path == '/api/logout':
                sessions.pop(self.token(), None); return self.send(json.dumps({'ok': True}), cookie='')
            if self.path == '/api/kids':
                if not self.parent(): return self.send(json.dumps({'error': 'Add children on the laptop itself.'}), code=403)
                add_kid(d['name'], d['age'], d['pin']); return self.send(json.dumps({'ok': True}))
            if self.path == '/api/placement':
                if not self.parent(): return self.send(json.dumps({'error': 'Use the laptop itself.'}), code=403)
                who = profile(str(d['name']))
                if not who: raise ValueError('Unknown name.')
                return self.send(json.dumps({'start': save_placement(who[0], who[1], {k: d['answers'].get(k) for k in QUIZ}), 'age': who[1]}))
            if self.path != '/api/answer': return self.send('not found', 'text/plain', 404)
            kid = self.kid()
            if not kid: return self.send(json.dumps({'error': 'login'}), code=401)
            sk, lv, n, qi = d['skill'], int(d['level']), int(d['num']), int(d['qi'])
            if not (1 <= n <= 9999 and allowed(*profile(kid), sk, lv)): raise ValueError('That sheet is not open yet.')
            qs = get_sheet(sk, n, lv)[0]
            if not 0 <= qi < len(qs): raise ValueError('No such question.')
            v = int(d.get('v', 0))
            if not 0 <= v <= 1000: raise ValueError('No such question.')
            qq = get_variant(sk, n, lv, qi, v)[0]
            if 'sig' in d and d['sig'] != sig(qq): return self.send(json.dumps({'error': 'stale'}), code=409)
            typed = str(d['text']).strip().replace(' ', '') if d.get('text') is not None and getattr(qq, 'typein', False) else None
            ok = int(typed == str(qq.opts[qq.ans])) if typed is not None else int(int(d['choice']) == qq.ans)
            ms_taken = max(0, min(int(d.get('ms', 0)), 3_600_000))
            c = db(); first = not c.execute('select 1 from attempts where kid=? and skill=? and level=? and num=? and qi=?', (kid, sk, lv, n, qi)).fetchone()
            c.execute('insert into attempts(ts,sid,skill,level,num,qi,kind,choice,correct,ms,typed,kid,mode,sig) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                      (time.time(), str(d['sid']), sk, lv, n, qi, qq.kind, -1 if typed is not None else int(d['choice']), ok,
                       ms_taken, typed, kid, 'test' if d.get('mode') == 'test' else None, sig(qs[qi])))  # a Fix-it try is filed under the slot's own question, so one right answer retires it
            c.commit(); c.close()
            backup()
            self.send(json.dumps({'correct': bool(ok), 'ans': qq.ans, 'why': qq.why, 'first': first, 'answer': str(qq.opts[qq.ans]),
                                  'xp': xp_for(lv, ok, typed is not None) if first else 0}))
        except ValueError as e: self.send(json.dumps({'error': str(e)}), code=400)
        except Exception:
            traceback.print_exc()
            self.send(json.dumps({'error': 'Bad request.'}), code=400)

    def log_message(self, *a): pass


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ThinkSheet Practice</title><style>
:root{--ink:#12324a;--sea:#0b6e7c;--deep:#0a4a59;--foam:#e6f4f3;--line:#c5e1e0;--sand:#ffe0a3;--sun:#ffc531;--coral:#b8331c;--leaf:#1b7340}
*{box-sizing:border-box}
body{margin:0;font:18px/1.45 ui-rounded,'Segoe UI Variable Text','Segoe UI',system-ui,sans-serif;background:var(--foam);color:var(--ink)}
h2,h3,header b,.play,.score{font-family:ui-rounded,'Baloo 2','Arial Rounded MT Bold','Segoe UI Variable Display','Segoe UI',sans-serif;line-height:1.2}
h2{margin:0 0 10px;font-size:26px}h3{margin:0 0 10px;font-size:21px}p{margin:8px 0}
header{position:relative;background:var(--deep);color:#fff;padding:12px 16px 10px;display:flex;flex-wrap:wrap;gap:8px;justify-content:space-between;align-items:center}
header::after{content:'';position:absolute;left:0;right:0;top:100%;height:12px;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='48' height='12'%3E%3Cpath d='M0 0h48v4c-12 0-12 8-24 8S12 4 0 4z' fill='%230a4a59'/%3E%3C/svg%3E")}
header b{font-size:24px}
nav{display:flex;flex-wrap:wrap;gap:6px}
nav button{color:#fff;background:#ffffff1f;border:0;box-shadow:none;padding:8px 12px;font-size:16px;border-radius:12px}
nav button:hover{background:#ffffff45}
main{max-width:720px;margin:0 auto;padding:24px 16px}
.card{background:#fff;border:2px solid var(--line);border-radius:20px;padding:18px;margin-bottom:16px}
button{font:inherit;cursor:pointer;border:2px solid var(--line);background:#fff;color:inherit;border-radius:14px;padding:12px 16px;box-shadow:0 3px 0 var(--line)}
button:hover:not(:disabled){border-color:var(--sea)}button:active:not(:disabled){transform:translateY(3px);box-shadow:none}
button:disabled{cursor:default}
:focus-visible{outline:3px solid var(--ink);outline-offset:2px}header :focus-visible{outline-color:#fff}
input{font:inherit;padding:10px;margin:12px 10px 0 0;border:2px solid #7ba5a8;border-radius:12px;width:200px;max-width:100%;color:var(--ink)}
.pri{background:var(--sea);color:#fff;border-color:var(--sea);font-weight:700;box-shadow:0 3px 0 var(--deep)}
.hi{display:flex;gap:14px;align-items:center;margin-bottom:14px}.hi>span{font-size:56px;line-height:1}.hi>div{flex:1;min-width:0}.hi h2{margin:0}
.bar{height:14px;background:#d3e9e8;border-radius:7px;overflow:hidden;margin:4px 0}.bar i{display:block;height:100%;background:var(--leaf)}
.trail{display:block;width:100%;height:auto;background:#bfe3e4;border-radius:20px;margin-bottom:12px}
.boat{animation:bob 2.4s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-5px)}}
.play{display:block;width:100%;font-size:28px;font-weight:700;padding:16px;background:var(--sun);border-color:var(--sun);box-shadow:0 5px 0 #b98700;margin-bottom:20px}
.play small{display:block;font-size:17px;font-weight:600}
.goal{display:flex;gap:6px;margin-top:8px}.goal i{flex:1;aspect-ratio:1;max-width:34px;border-radius:50%;background:#d3e9e8}.goal i.on{background:var(--sun)}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse}td,th{padding:6px;text-align:left;border-bottom:1px solid var(--line)}
.grid{border-collapse:separate;border-spacing:4px;table-layout:fixed}.grid th,.grid td{border:0;padding:6px 3px;text-align:center;font-size:15px;line-height:1.25;border-radius:10px;overflow-wrap:break-word}
.grid th[scope=row]{text-align:left}.grid col.name{width:32%}
.grid td{background:#eef5f5;color:#45646f}.grid td b{display:block;font-size:20px}.grid td small{display:block}
.grid td.good,.key.good{background:#c9ecd5;color:var(--ink)}.grid td.mid,.key.mid{background:#ffe8a6;color:var(--ink)}.grid td.low,.key.low{background:#fbd3ca;color:var(--ink)}
.grid td.here{outline:3px solid var(--sea);outline-offset:-3px}.key{padding:0 6px;border-radius:6px}
summary{cursor:pointer;font-weight:700}
.row{display:flex;gap:10px;flex-wrap:wrap}.row>button{flex:1;min-width:140px}.sel{border-color:var(--sea);background:#d8f0ee;font-weight:700}
.map{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:10px 0}.map button{border-radius:50%;aspect-ratio:1;padding:0;font-size:22px;font-weight:700}.map small{display:block;font-size:13px;color:#8a6100}
.stats{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;text-align:center}.stats b{font-size:28px;display:block}
.stones{display:flex;gap:5px;list-style:none;padding:0;margin:0 0 6px}.stones li{flex:1;height:14px;border-radius:7px;background:#fff;border:2px solid #9cc9c8}
.stones li.ok{background:var(--leaf);border-color:var(--leaf)}.stones li.bad{background:var(--coral);border-color:var(--coral)}.stones li.sent{background:var(--sea);border-color:var(--sea)}.stones li.now{background:var(--sun);border-color:#8a6100}
.total{text-align:right;margin:0 0 10px;font-variant-numeric:tabular-nums}
.top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}
.clock{display:flex;flex-direction:column;align-items:center;font-size:13px;text-align:center;width:92px;flex:none}
.clock svg{width:68px;height:68px}.clock circle{fill:none;stroke-width:4}.clock circle.face{fill:#fff;stroke:var(--line)}.clock circle.left{stroke:var(--sea);transform:rotate(-90deg);transform-origin:50% 50%}
.clock text{font-size:12px;font-weight:700;fill:var(--ink);text-anchor:middle;dominant-baseline:central}
.opts{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:14px}.opts button{display:flex;align-items:center;gap:10px;text-align:left;min-height:64px}.opts img{max-width:100%;min-width:0}
.L{font-weight:700;color:var(--sea)}.opts button.ok{background:#d8f2e0;border-color:var(--leaf)}.opts button.bad{background:#fde2dc;border-color:var(--coral)}
input.ok{background:#d8f2e0;border-color:var(--leaf)}input.bad{background:#fde2dc;border-color:var(--coral)}
.fb{margin-top:14px;padding:12px;border-radius:12px;font-weight:600}.fb.ok{background:#d8f2e0;color:#0f4d2a}.fb.bad{background:#fde2dc;color:#7c2110}
.err{color:var(--coral);font-weight:700}
.flash{font-size:34px;line-height:1.7;white-space:pre-wrap;text-align:center;font-weight:700;letter-spacing:2px;margin:14px 0}.big{font-size:30px;line-height:1.6;letter-spacing:2px}.fig{max-width:100%;display:block;margin:10px 0}
.score{font-size:56px;font-weight:700;line-height:1.1}.stars{font-size:46px;color:#d99a00;letter-spacing:6px}
.pop{position:fixed;top:45%;left:50%;font-size:26px;pointer-events:none}
@media(prefers-reduced-motion:reduce){.boat{animation:none}}
@media(max-width:520px){.opts{grid-template-columns:1fr}.stats{grid-template-columns:1fr 1fr}.card{padding:14px}nav button{padding:7px 9px;font-size:14px}.grid th,.grid td{font-size:13px}.grid td b{font-size:17px}}
</style></head><body><header><b>ThinkSheet</b><nav><button onclick="home()">Home</button><button onclick="players()">Players</button><button onclick="prog()">My profile</button><button onclick="rev()">Review</button><button onclick="logout()">Log out</button></nav></header><main id="m"></main>
<script>
const $=s=>document.querySelector(s),m=$('#m');let S={skill:'Numerical Ability',level:0,num:1,mode:'practice'},P={},st;
const E=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h!=null)e.textContent=h;return e};
const G=(tag,attrs,text)=>{const e=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const k in attrs)e.setAttribute(k,attrs[k]);if(text!=null)e.textContent=text;return e};
const DOWN='Cannot reach the practice app. Check the internet, then try again.';
async function api(u,o){let r,d;try{r=await fetch(u,o);d=await r.json()}catch(e){throw Error(DOWN)}
 if(r.status==401){loginPage();return new Promise(()=>{})}
 if(d.error&&d.error!='stale')throw Error(d.error);return d}
const post=(u,b)=>fetch(u,{method:'POST',body:JSON.stringify(b)}).then(r=>r.json()).catch(()=>({error:DOWN}));
addEventListener('unhandledrejection',e=>{m.innerHTML='';const c=E('div','card'),b=E('button','pri','Try again');b.onclick=home;c.append(E('h2','','That did not load'),E('p','',e.reason.message),b);m.append(c)});
async function loginPage(msg){const d=await api('/api/kids');m.innerHTML='';const c=E('div','card');
 if(d.locked){const code=field('Family code','text'),err=E('p','err');const go=async()=>{const x=await post('/api/family',{code:code.value});if(x.error){err.textContent=x.error;return}loginPage()};
  const g=E('button','pri','Open ▶');g.onclick=go;code.onkeydown=e=>{if(e.key==='Enter')go()};c.append(E('h2','','Enter the family code'),E('p','','Ask a parent. This device only needs it once.'),code,g,err);m.append(c);return}
 c.append(E('h2','','Who is playing?'));
 if(!d.kids.length)c.append(E('p','','No children added yet. A parent adds them below, on the laptop.'));
 const r=E('div','row');const pin=field('PIN (4 digits)','password');let who=null;const err=E('p','err',msg||'');
 const go=async()=>{if(!who){err.textContent='Tap your name first.';return}const x=await post('/api/login',{name:who,pin:pin.value});if(x.error){err.textContent=x.error;pin.value='';return}S={skill:'Numerical Ability',level:0,num:1,mode:'practice'};home()};
 d.kids.forEach(k=>{const b=E('button','',k);b.onclick=()=>{who=k;[...r.children].forEach(x=>x.className='');b.className='sel';pin.focus()};r.append(b)});
 const g=E('button','pri','Log in ▶');g.onclick=go;pin.onkeydown=e=>{if(e.key==='Enter')go()};c.append(r,pin,g,err);m.append(c);
 if(d.parent){const a=E('div','card');a.append(E('h3','','Parent: add a child (this laptop only)'));a.append(E('p','',`Family code for other devices: ${d.code.slice(0,5)}-${d.code.slice(5)}`));const n=field('Name','text'),ag=field('Age','number'),p=field('New 4-digit PIN','password'),e=E('p','err');
  const b=E('button','','Add child');b.onclick=async()=>{const x=await post('/api/kids',{name:n.value,age:ag.value,pin:p.value});if(x.error){e.textContent=x.error;return}loginPage()};const f=E('button','','Family report: compare the children');f.onclick=family;const qz=E('button','','Parent quiz: set a child\'s starting level');qz.onclick=()=>quiz(d.kids);a.append(n,ag,p,b,e,f,qz);m.append(a)}}
const QUIZ=[['reading','Reading',['Cannot read yet','Knows letters and sounds','Reads short sentences alone','Reads a paragraph alone']],
['counting','Counting and sums',['Counts to 10','Counts 10 objects correctly','Adds small numbers (up to 10)','Adds and takes away up to 20 or more']],
['patterns','Patterns',['Cannot continue a colour pattern yet','Continues red, blue, red, blue','Continues 2, 4, 6 and says the rule']],
['memory','Memory',['Repeats 3 digits','Repeats 4 digits','Repeats 5 digits','Repeats 6 or more digits']],
['focus','Focus on one activity',['Under 5 minutes','About 5 to 10 minutes','About 10 to 15 minutes','20 minutes or more']]];
function quiz(names){m.innerHTML='';const c=E('div','card');c.append(E('h2','','Parent quiz: where should we start?'),E('small','','About two minutes. This is a first guess only: the app keeps moving each skill up or down from real scores.'));
 const who=E('select');who.setAttribute('aria-label','Child');names.forEach(n=>who.append(new Option(n,n)));c.append(E('h3','','Child'),who);
 const sel=QUIZ.map(([k,t,o])=>{c.append(E('h3','',t));const s=E('select');s.setAttribute('aria-label',t);o.forEach((x,i)=>s.append(new Option(x,i)));c.append(s);return s});
 const out=E('div'),go=E('button','pri','Save starting levels');go.style.marginTop='14px';
 go.onclick=async()=>{const answers={};QUIZ.forEach(([k],i)=>answers[k]=+sel[i].value);const x=await post('/api/placement',{name:who.value,answers});out.innerHTML='';
  if(x.error){out.append(E('p','err',x.error));return}
  out.append(E('h3','','Starting levels for '+who.value));Object.entries(x.start).forEach(([k,v])=>out.append(E('p','',k+': Level '+v)));
  if(x.age<=5)out.append(E('p','','Ages 4 and 5: sit beside your child. Level 0 is made for this age: short questions, mostly pictures. Verbal and Feelings still need a grown-up to read, and the Read to me button reads each question aloud.'))};
 const back=E('button','','Back');back.onclick=loginPage;c.append(go,out,back);m.append(c)}
async function family(){const all=await api('/api/family-report');m.innerHTML='';const c=E('div','card scroll');c.append(E('h2','','Compare the children'),
  table(['Skill',...all.map(k=>`${k.name} (${k.age})`)],[...new Set(all.flatMap(k=>k.skills.map(x=>x.skill)))].map(s=>[LOOK[s][1],...all.map(k=>{const x=k.skills.find(y=>y.skill==s);return!x||!x.answers?'Not tried':x.answers<10?`Too few answers (${x.answers})`:`${x.level==null?'Free practice':'Level '+x.level}: ${x.pct}% right`})])),
  E('p','','Children of different ages start at different levels. Compare each child with their own past rather than with each other.'));
 const back=E('button','','Back');back.onclick=()=>loginPage();c.append(back);m.append(c,...all.map(profileCard))}
function radar(skills){const a=skills.filter(x=>x.skill!='Mixed'),got=x=>x.answers>=10;
 const pt=(i,r)=>{const t=i*2*Math.PI/a.length-Math.PI/2;return[200+r*Math.cos(t),150+r*Math.sin(t)].map(v=>v.toFixed(1))};
 const poly=(ps,st)=>`<polygon points="${ps.join(' ')}" style="${st}"/>`,ring=(r,st)=>poly(a.map((_,i)=>pt(i,r)),st);
 let s=[25,50,75,100].map(r=>ring(r,'fill:none;stroke:var(--line)')).join('')+a.map((_,i)=>`<path d="M200 150L${pt(i,100)}" style="stroke:var(--line)"/>`).join('')
  +ring(80,'fill:none;stroke:var(--leaf);stroke-width:2;stroke-dasharray:6 4')
  +poly(a.map((x,i)=>got(x)?pt(i,x.pct):null).filter(p=>p),'fill:var(--sea);fill-opacity:.18;stroke:var(--sea);stroke-width:2.5');
 a.forEach((x,i)=>{if(got(x)){const[cx,cy]=pt(i,x.pct);s+=`<circle cx="${cx}" cy="${cy}" r="4" style="fill:var(--sea)"/>`}
  const[lx,ly]=pt(i,122),at=lx>205?'start':lx<195?'end':'middle';
  s+=`<text x="${lx}" y="${ly}" text-anchor="${at}" style="fill:var(--ink);font-size:12px;font-weight:700">${LOOK[x.skill][1].replace('&','&amp;')}<tspan x="${lx}" dy="14" style="font-weight:400">${got(x)?x.pct+'% right':'not enough yet'}</tspan></text>`});
 const d=E('div');d.innerHTML=`<svg viewBox="-20 0 440 300" style="display:block;width:100%;max-width:520px;margin:auto" role="img" aria-label="${a.map(x=>LOOK[x.skill][1].replace('&','and')+': '+(got(x)?x.pct+' percent right':'not enough answers')).join(', ')}. Target 80 percent.">${s}</svg>`;
 d.append(E('small','','Solid shape: right on the first try now. Dashed line: target of 80%.'));return d}
function profileCard(A){const c=E('div','card scroll');c.append(E('h3','',`Analysis profile: ${A.name}, age ${A.age}`));
 const v=E('p','',`${A.verdict}. ${A.why}`);v.style.fontWeight=700;c.append(v);if(A.trend)c.append(E('p','',A.trend));
 c.append(E('p','',A.last?`Last played: ${A.last}. Second-chance puzzles waiting: ${A.fix}.`:'Has not played yet.'),table(['Week starting','Days played','Sheets','Answers','Right first try'],A.weeks.map(w=>[w.start,w.days,w.sheets,w.answers,w.pct==null?'-':w.pct+'%'])),radar(A.skills));
 c.append(table(['Skill','Level','Right','Seconds each','Quick wrong','Last sheets /10','What it means'],A.skills.map(x=>[LOOK[x.skill][1],x.level??'-',x.answers<10?(x.answers?`Too few (${x.answers})`:'-'):x.pct+'%',x.secs??'-',x.guesses,x.sheets.join(', ')||'-',x.verdict])),
  E('small','',`From the last 20 questions in each skill, first try only. Repeat answers left out: ${A.repeats}. This shows progress in this app, not a school or IQ score.`));return c}
function field(hint,type){const i=E('input');i.type=type;i.placeholder=hint;i.setAttribute('aria-label',hint);i.autocomplete='off';if(type!='text')i.inputMode='numeric';return i}
async function logout(){await post('/api/logout',{});loginPage()}
const LOOK={'Numerical Ability':['🔢','Numbers'],'Analytical Thinking':['🧩','Thinking'],'Visual':['👁','Visual'],'Verbal':['🗣','Verbal'],'Memory & Concentration':['🧠','Memory & Focus'],'Feelings & Friends':['💛','Feelings'],'Mixed':['⭐','Mixed']};
const levelOf=(P,k)=>P.skills.find(x=>x.skill==k).level;
function playStop(P){const k=P.queue[0],lv=levelOf(P,k);S={skill:k,level:lv,num:P.next[k+'|'+lv]||1,mode:P.stop%5?'practice':'test',journey:true,free:S.free};start()}
function trail(P){const k=P.queue[0],w=G('svg',{viewBox:'0 0 420 190',class:'trail',role:'img','aria-label':`Journey map. You are at stop ${P.stop}: ${LOOK[k][1]}.`});
 const x=i=>30+60*i,y=i=>i%2?74:128;let d=`M${x(0)} ${y(0)}`;for(let i=1;i<7;i++)d+=` C${x(i-1)+30} ${y(i-1)} ${x(i)-30} ${y(i)} ${x(i)} ${y(i)}`;
 for(const [a,b] of [[24,30],[150,166],[268,24],[372,160]])w.append(G('path',{d:`M${a-18} ${b}q9 -7 18 0t18 0`,fill:'none',stroke:'#fff','stroke-width':3,'stroke-linecap':'round'}));
 w.append(G('path',{d,fill:'none',stroke:'#0a4a59','stroke-width':3,'stroke-dasharray':'2 9','stroke-linecap':'round'}));
 const say=(a,b,t,size,extra)=>G('text',{x:a,y:b,'text-anchor':'middle','dominant-baseline':'central','font-size':size,'font-weight':700,fill:'#12324a',...extra},t);
 for(let i=0;i<7;i++){const at=i-3,done=P.path.length+at;
  if(at<0&&done<0){w.append(G('circle',{cx:x(i),cy:y(i),r:6,fill:'#fff'}));continue}
  const g=G('g',at>0?{opacity:.6}:{});g.append(G('ellipse',{cx:x(i),cy:y(i)+(at?8:14),rx:at?25:36,ry:at?13:18,fill:'#ffe0a3',stroke:'#b98700','stroke-width':2}));
  if(at<0)g.append(say(x(i),y(i)+6,'★'.repeat(P.path[done]),14,{fill:'#8a6100'}));else g.append(say(x(i),y(i)-(at?2:4),LOOK[P.queue[at]][0],at?24:40));
  g.append(say(x(i),y(i)+(at?32:44),at?P.stop+at:'Stop '+P.stop,at?13:15));w.append(g)}
 w.append(say(x(3),y(3)-42,'⛵',30,{class:'boat'}));return w}
function levelGrid(P,full){const c=E('div','card');c.append(E('h3','','My levels'));
 const lvs=[...new Set([...P.levels,...P.grid.map(x=>x.level),...P.skills.map(x=>x.peak)])].sort();
 const t=E('table','grid'),cg=E('colgroup'),h=E('tr');cg.append(E('col','name'),...lvs.map(()=>E('col')));h.append(E('td'));h.firstChild.style.background='none';
 lvs.forEach(l=>{const th=E('th','','Level '+l);th.scope='col';h.append(th)});t.append(cg,h);
 Object.keys(LOOK).filter(k=>k!='Mixed'||P.grid.some(x=>x.skill==k)).forEach(k=>{const sk=P.skills.find(x=>x.skill==k),tr=E('tr'),th=E('th','',`${LOOK[k][0]} ${LOOK[k][1]}`);th.scope='row';tr.append(th);
  lvs.forEach(l=>{const g=P.grid.find(x=>x.skill==k&&x.level==l),td=E('td');
   if(g){const pc=Math.round(100*g.right/g.n);td.className=pc>=80?'good':pc>=50?'mid':'low';td.append(E('b','',pc+'%'),E('small','',`${g.right} of ${g.n}`));if(full)td.append(E('small','',`${g.secs}s each`))}
   else if(k=='Feelings & Friends'&&l>3)td.textContent='–';
   else if(!sk||P.levels.includes(l)||l<=sk.peak)td.textContent='Not yet';
   else{td.textContent='🔒';td.setAttribute('aria-label','Locked')}
   if(sk&&sk.level==l){td.classList.add('here');td.append(E('small','','You are here'))}
   tr.append(td)});t.append(tr)});
 const key=E('p','','Right on the first try: ');key.append(E('span','key good','80% or more'),' ',E('span','key mid','50 to 79%'),' ',E('span','key low','under 50%'));
 c.append(t,key,E('small','','Score 8 or more out of 10 two times in a row to move up a level.'));return c}
function levelTotals(P){const c=E('div','card scroll');c.append(E('h3','','Each level in total'));if(!P.grid.length){c.append(E('p','','Answer a question to see this.'));return c}
 const rows=[...new Set(P.grid.map(x=>x.level))].sort().map(l=>{const g=P.grid.filter(x=>x.level==l),sum=f=>g.reduce((a,x)=>a+f(x),0),n=sum(x=>x.n),r=sum(x=>x.right);
  return[l,`${r} of ${n} (${Math.round(100*r/n)}%)`,Math.round(sum(x=>x.secs*x.n)/n)+'s',sum(x=>x.sheets)]});
 c.append(table(['Level','Right first try','Time per question','Sheets finished'],rows));return c}
function table(head,rows){const t=E('table'),h=E('tr');head.forEach(v=>h.append(E('th','',v)));t.append(h);rows.forEach(r=>{const tr=E('tr');r.forEach(v=>tr.append(E('td','',v)));t.append(tr)});return t}
function rankBar(r){const b=E('div','bar');b.append(E('i'));b.firstChild.style.width=(r.to?100*(r.xp-r.from)/(r.to-r.from):100)+'%';return b}
function goalCard(P){const c=E('div','card');c.append(E('b','',P.today>=10?`🎁 Daily goal done! ${P.today} right today.`:`🎯 Today's goal: ${P.today} of 10 right`));
 const r=E('div','goal');r.setAttribute('aria-hidden','true');for(let i=0;i<10;i++)r.append(E('i',i<P.today?'on':''));c.append(r);return c}
async function home(){P=await api('/api/progress');m.innerHTML='';
 if(!P.levels.includes(S.level)){S.level=P.levels[0];S.num=P.next[S.skill+'|'+S.level]||1}
 const h=E('div','hi'),who=E('div');who.append(E('h2','',`Hi ${P.name}!`),E('div','',`${P.rank.name}, ${P.rank.xp} XP. 🔥 ${P.streak}-day streak`),rankBar(P.rank));h.append(E('span','',P.rank.emoji),who);
 const k=P.queue[0],test=P.stop%5==0,play=E('button','play',`▶ Play ${LOOK[k][1]}`);play.append(E('small','',`Level ${levelOf(P,k)}`+(test?'. ⭐ Checkpoint: answers come at the end':'')));play.onclick=()=>playStop(P);
 const key=E('small','','Each stop is one sheet. ★★★ = all right, ★★ = 7 or more, ★ = keep practising.');key.style.cssText='display:block;margin:-6px 0 12px;text-align:center';
 m.append(h,trail(P),key,play);
 if(P.fix){const f=E('button','',`🔁 Second chance: ${P.fix} puzzle${P.fix>1?'s':''} to try again`);f.append(E('small','','Same kind of puzzle, new numbers. No points, no rush.'));f.style.cssText='width:100%;margin-bottom:14px;display:grid;gap:4px';f.onclick=fixRound;m.append(f)}
 m.append(goalCard(P));const rv=await rivals();if(rv)m.append(rv);m.append(levelGrid(P));
 const b=E('div','card');b.append(E('h3','','My badges'),badgeLine(P.badges));m.append(b);
 const c=E('details','card');c.open=!!S.free;c.ontoggle=()=>S.free=c.open;c.append(E('summary','','🎒 Free practice: choose my own sheet'));
 c.append(E('br'));c.append(E('b','','Pick a skill'));const r1=E('div','row');
 [['Numerical Ability','🔢 Numbers'],['Analytical Thinking','🧩 Thinking'],['Visual','👁 Visual'],['Verbal','🗣 Verbal'],['Memory & Concentration','🧠 Memory & Focus'],['Mixed','⭐ Mixed'],['Feelings & Friends','💛 Feelings']].forEach(([k,l])=>{const b=E('button',S.skill==k?'sel':'',l);b.onclick=()=>{S.skill=k;if(k=='Feelings & Friends'&&S.level>3)S.level=P.levels[0];S.num=P.next[k+'|'+S.level]||1;home2()};r1.append(b)});
 c.append(r1);c.append(E('br'));c.append(E('b','','Level'));const r2=E('div','row');
 [[0,'0 · Little'],[1,'1 · Easy'],[2,'2 · Medium'],[3,'3 · Hard'],[4,'4 · Challenge'],[5,'5 · Genius']].filter(([k])=>P.levels.includes(k)&&k<=(S.skill=='Feelings & Friends'?3:5)).forEach(([k,l])=>{const b=E('button',S.level==k?'sel':'',l);b.onclick=()=>{S.level=k;S.num=P.next[S.skill+'|'+k]||1;home2()};r2.append(b)});
 c.append(r2);c.append(E('br'));c.append(starMap());
 c.append(E('br'));c.append(E('br'));const r3=E('div','row');[['practice','✏️ Practice (answers shown)'],['test','📝 Test (score at the end)']].forEach(([k,l])=>{const b=E('button',S.mode==k?'sel':'',l);b.onclick=()=>{S.mode=k;home()};r3.append(b)});c.append(r3);
 c.append(E('br'));const go=E('button','pri',S.mode=='test'?'Start test ▶':'Start sheet ▶');go.onclick=()=>{S.journey=false;start()};c.append(go);m.append(c)}
async function rivals(){const d=await api('/api/board');if(d.players.length<2)return null;
 const c=E('button','card');c.style.cssText='width:100%;text-align:left;display:grid;gap:6px;font-weight:400';c.append(E('b','','🏆 Who is ahead this week?'));
 d.players.forEach((p,i)=>c.append(E('span','',`${['🥇','🥈','🥉'][i]||'⭐'} ${p.name==d.me?'You':p.name}: ${p.rank.emoji} ${p.rank.name}, ${p.xp} XP, ${p.week.right} right this week`)));
 const me=d.players.find(p=>p.name==d.me),o=d.players.find(p=>p.name!=d.me),g=me.week.right-o.week.right;
 c.append(E('small','',g>0?`You are ${g} right answer${g>1?'s':''} ahead of ${o.name}.`:g<0?`${o.name} is ${-g} right answer${g<-1?'s':''} ahead. Catch up!`:`You and ${o.name} are level this week.`));c.onclick=players;return c}
async function players(){const d=await api('/api/board');m.innerHTML='';const c=E('div','card');c.append(E('h2','','🏆 Players this week'),E('small','','Ordered by new questions answered right since Monday.'));m.append(c);
 d.players.forEach((p,i)=>{const k=E('div','card');if(p.name==d.me)k.style.borderColor='var(--sea)';
  k.append(E('h3','',`${['🥇','🥈','🥉'][i]||'⭐'} ${p.name} · ${p.rank.emoji} ${p.rank.name}`),E('p','',`This week: ${p.week.right} right · ${p.week.answered} answered · ${p.week.days} day(s) played`),
   E('p','',`All time: ${p.xp} XP · ${p.sheets} sheets · 🔥 ${p.streak}-day streak`),badgeLine(p.badges));m.append(k)})}
function badgeLine(b){return E('p','',b.length?b.join('   '):'No badges yet. Finish a sheet to win the first one.')}
function starMap(){const w=E('div'),first=Math.floor((S.num-1)/10)*10+1,island=(first-1)/10+1;
 const h=E('div','row');const back=E('button','','◀'),fwd=E('button','','▶');back.setAttribute('aria-label','Previous island');fwd.setAttribute('aria-label','Next island');back.disabled=island==1;
 back.onclick=()=>{S.num=first-10;home()};fwd.onclick=()=>{S.num=first+10;home()};h.append(back,E('b','',`🏝️ Island ${island}: pick a stepping stone`),fwd);w.append(h);
 const g=E('div','map');for(let n=first;n<first+10;n++){const won=P.stars[S.skill+'|'+S.level+'|'+n]||0;const b=E('button',S.num==n?'sel':'',n);b.append(E('small','','★'.repeat(won)+'☆'.repeat(3-won)));b.onclick=()=>{S.num=n;home()};g.append(b)}w.append(g);return w}
const calm=matchMedia('(prefers-reduced-motion: reduce)').matches;let audio;
function chime(notes){try{audio=audio||new AudioContext();notes.forEach((f,k)=>{const o=audio.createOscillator(),g=audio.createGain(),t=audio.currentTime+k*.11;o.frequency.value=f;g.gain.setValueAtTime(.12,t);g.gain.exponentialRampToValueAtTime(.001,t+.25);o.connect(g).connect(audio.destination);o.start(t);o.stop(t+.25)})}catch(e){}}
function party(count){if(calm)return;for(let i=0;i<count;i++){const p=E('span','pop',['⭐','🎉','✨','🎈','🌟'][i%5]);p.setAttribute('aria-hidden','true');document.body.append(p);
 p.animate([{transform:'translate(0,0)',opacity:1},{transform:`translate(${(Math.random()-.5)*600}px,${(Math.random()-.6)*500}px) rotate(${Math.random()*360}deg)`,opacity:0}],{duration:900+Math.random()*500,easing:'ease-out'}).onfinish=()=>p.remove()}}
function home2(){S.num=P.next[S.skill+'|'+S.level]||S.num;home()}
function rankCard(P){const r=P.rank,c=E('div','card');const buddy=E('div','',r.emoji);buddy.style.cssText='font-size:56px;line-height:1.2';c.append(buddy,E('h3','',`${r.name} · ${r.xp} XP`+(P.grade!='-'?` · Grade ${P.grade}`:'')),rankBar(r),E('small','',r.to?`${r.to-r.xp} XP to reach ${r.next}`:'Top rank reached!'));return c}
const mmss=ms=>`${Math.floor(ms/60000)}:${String(Math.floor(ms/1000)%60).padStart(2,'0')}`;
async function start(){clearInterval(st&&st.iv);m.innerHTML='<div class="card">Loading…</div>';const P0=await api('/api/progress');const d=await api(`/api/sheet?skill=${encodeURIComponent(S.skill)}&num=${S.num}&level=${S.level}`);
 st={qs:d.questions.map((q,qi)=>({...q,skill:S.skill,level:S.level,num:S.num,qi})),test:S.mode=='test',limit:d.limit,i:0,right:0,combo:0,marks:[],spent:0,repeat:0,sid:'s'+Date.now(),xp0:P0.xp,rank0:P0.rank.name,lv0:(P0.skills.find(x=>x.skill==S.skill)||{}).level,log:[]};show()}
async function fixRound(){clearInterval(st&&st.iv);m.innerHTML='<div class="card">Loading…</div>';const d=await api('/api/fixit');if(!d.questions.length){home();return}
 st={qs:d.questions,fix:true,i:0,right:0,combo:0,marks:[],spent:0,repeat:0,sid:'f'+Date.now(),log:[]};show()}
function stones(){const o=E('ol','stones');o.setAttribute('aria-label',`Question ${st.i+1} of ${st.qs.length}`);st.qs.forEach((q,k)=>o.append(E('li',k<st.i?st.marks[k]:k==st.i?'now':'')));return o}
function clockBox(){const box=E('div','clock'),svg=G('svg',{viewBox:'0 0 36 36',role:'timer','aria-label':`Question clock: ${st.limit} seconds`}),limit=st.limit;
 const arc=G('circle',{class:'left',cx:18,cy:18,r:16,pathLength:100,'stroke-dasharray':100,'stroke-dashoffset':0}),num=G('text',{x:18,y:18},mmss(limit*1000)),say=E('span','','Get ready');
 svg.append(G('circle',{class:'face',cx:18,cy:18,r:16}),arc,num);box.append(svg,say);
 box.run=()=>{const sheet=st;let iv;const tick=()=>{if(!document.body.contains(box)){clearInterval(iv);return}
   const used=Date.now()-sheet.t0,left=Math.max(0,limit*1000-used);
   num.textContent=mmss(Math.ceil(left/1000)*1000);arc.setAttribute('stroke-dashoffset',Math.min(100,used/limit/10));arc.style.display=left?'':'none';
   say.textContent=left?'Think it through':'No rush now';sheet.total.textContent='Sheet time '+mmss(sheet.spent+used)};
  clearInterval(sheet.iv);iv=sheet.iv=setInterval(tick,250);tick()};
 return box}
function memorise(q){clearInterval(st.iv);m.innerHTML='';const c=E('div','card');c.append(E('h3','',`Question ${st.i+1}: look and remember 👀`),E('div','flash',q.flash));const t=E('p','');c.append(t);m.append(stones(),c);let n=q.secs,iv=0;
 const tick=()=>{if(!document.body.contains(c))clearInterval(iv);else if(n<=0){clearInterval(iv);st.seen=true;show()}else t.textContent=`Hiding in ${n--}…`};tick();iv=setInterval(tick,1000)}
function show(){const q=st.qs[st.i];if(q.flash&&!st.seen){memorise(q);return}st.seen=false;clearInterval(st.iv);m.innerHTML='';
 st.stones=stones();st.total=E('p','total',st.fix?'Puzzles you missed before, with new numbers. No clock, no points. Have another go!':'Sheet time '+mmss(st.spent));m.append(st.stones,st.total);
 const c=E('div','card'),top=E('div','top'),words=E('div'),clock=st.fix?null:clockBox();words.append(E('h3','',`Question ${st.i+1} of ${st.qs.length}`));
 const t=E('p','');t.style.fontWeight=700;q.text.split('\n').forEach((l,k)=>{if(k)t.append(E('br'));t.append(k&&q.skill=='Memory & Concentration'?E('span','big',l):document.createTextNode(l))});words.append(t);if(window.speechSynthesis&&q.skill!='Memory & Concentration'){const sp=E('button','','🔊 Read to me');sp.onclick=()=>{speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance(q.text.replace(/_+/g,' blank ').replace(/([^.?!])$/,'$1.')+' '+q.opts.map((o,i)=>o.text?'ABCDEF'[i]+'. '+o.text+'.':'').join(' ')))};words.append(sp)}top.append(words);if(clock)top.append(clock);c.append(top);
 if(q.fig){const im=E('img','fig');im.src=q.fig;im.alt='Picture for this question';c.append(im)}
 const sheet=st,begin=()=>{sheet.t0=Date.now();clock?.run()};
 if(q.typein){const i=field('Type your answer','text');i.inputMode='numeric';i.style.fontSize='24px';i.style.width='280px';
  const b=E('button','pri','Check ✔');b.style.marginTop='14px';const go=()=>{if(i.value.trim()===''||b.disabled)return;i.disabled=b.disabled=true;send({text:i.value},c,i,[i,b])};b.onclick=go;i.onkeydown=e=>{if(e.key==='Enter')go()};
  c.append(i,b);m.append(c);i.focus();begin();return}
 const o=E('div','opts');q.opts.forEach((op,k)=>{const b=E('button');b.append(E('span','L','abcd'[k]+')'));if(op.img){const im=E('img');im.src=op.img;im.alt='Picture '+'abcd'[k];b.append(im)}else b.append(document.createTextNode(op.text));b.onclick=()=>pick(k,o,c);o.append(b)});
 c.append(o);m.append(c);
 if(!q.flash){o.style.display='none';let n=q.level>=3?5:3;const w=E('h3','',`🧠 Think first… ${n}`);c.append(w);
  const iv=setInterval(()=>{if(!document.body.contains(w)){clearInterval(iv);return}if(--n<=0){clearInterval(iv);w.remove();o.style.display='';begin()}else w.textContent=`🧠 Think first… ${n}`},1000)}else begin()}
function pick(k,o,c){const bs=[...o.children];bs.forEach(b=>b.disabled=true);send({choice:k},c,o,bs)}
async function send(a,c,o,controls){
 const q=st.qs[st.i],ms=Date.now()-st.t0;clearInterval(st.iv);c.querySelector('.err')?.remove();let r;
 try{r=await api('/api/answer',{method:'POST',body:JSON.stringify({sig:q.sig,sid:st.sid,skill:q.skill,num:q.num,level:q.level,qi:q.qi,v:q.v||0,mode:st.test?'test':'practice',ms,choice:-1,...a})})}
 catch(e){if(!document.body.contains(c))return;controls.forEach(b=>b.disabled=false);c.append(E('p','err','Your answer was not saved. '+e.message));c.querySelector('.clock')?.run();return}
 if(!document.body.contains(c))return;
 if(r.error=='stale'){alert('The practice app was updated, so this sheet has changed. Starting again from question 1.');st.fix?fixRound():start();return}
 const typed=a.text!==undefined;st.log.push({qi:st.i,choice:a.choice,typed:a.text,answer:r.answer,ans:r.ans,why:r.why,ok:r.correct});
 st.spent+=ms;st.right+=r.correct;st.repeat+=!r.first;st.marks[st.i]=st.test?'sent':r.correct?'ok':'bad';
 if(st.test){st.i++;st.i<st.qs.length?show():done();return}
 st.stones.children[st.i].className=st.marks[st.i];if(!st.fix)st.total.textContent='Sheet time '+mmss(st.spent);
 if(!typed){const bs=[...o.children];bs[r.ans].classList.add('ok');if(!r.correct)bs[a.choice].classList.add('bad')}else o.classList.add(r.correct?'ok':'bad');
 st.combo=r.correct?st.combo+1:0;if(r.correct){chime([660,880]);party(8);if(st.combo>=3){const h=E('h3','',`🔥 ${st.combo} in a row!`);h.style.margin='14px 0 0';c.append(h)}}else chime([300]);
 const good=st.fix?'✅ Got it this time! You worked that one out.':!r.first?'✅ Correct! Points count the first time only.':`✅ Correct! +${r.xp} XP`;
 const f=E('div','fb '+(r.correct?'ok':'bad'),r.correct?good:`❌ Not quite. The answer is ${typed?r.answer:'abcd'[r.ans]+')'}.`);const w=E('div','',r.why);w.style.cssText='margin-top:8px;font-weight:400';f.append(w);if(!r.correct&&ms<4000)f.append(E('div','','🐢 That was quick. Read it all before you tap next time.'));f.setAttribute('role','status');c.append(f);
 const n=E('button','pri',st.i+1<st.qs.length?'Next ▶':st.fix?'Finish':'See my score');n.style.marginTop='12px';n.onclick=()=>{st.i++;st.i<st.qs.length?show():done()};c.append(n);n.focus()}
async function done(){clearInterval(st.iv);
 if(st.fix){m.innerHTML='';const c=E('div','card'),h=E('button','pri','Home');h.onclick=home;c.append(E('h2','',`🔁 You fixed ${st.right} of ${st.qs.length}`),E('p','',st.right<st.qs.length?'The others will come back another day.':'All of those are sorted.'),h);m.append(c);return}
 const n=st.qs.length,p=st.right/n,P2=await api('/api/progress');m.innerHTML='';const c=E('div','card'),won=st.right==n?3:st.right>=7?2:1;
 c.append(E('div','stars','★'.repeat(won)+'☆'.repeat(3-won)),E('div','score',`${st.right} / ${n}`),E('h2','',p>=.9?'🌟 Superstar!':p>=.7?'👏 Great job!':p>=.5?'👍 Good effort!':'💪 Keep practising!'));
 c.append(E('p','',`Grade ${p==1?'A+':p>=.9?'A':p>=.8?'B':p>=.7?'C':'D'}. ⭐ +${P2.xp-st.xp0} XP this sheet.`));
 c.append(E('p','',`⏱ Your time: ${mmss(st.spent)}.`));
 if(st.repeat)c.append(E('p','',`You had answered ${st.repeat} of these before, so they added no points. A new sheet will.`));
 if(P2.rank.name!=st.rank0){const u=E('h3','',`🎉 New rank: ${P2.rank.emoji} ${P2.rank.name}!`);u.style.color='var(--leaf)';c.append(u)}
 const lv=(P2.skills.find(x=>x.skill==S.skill)||{}).level;if(lv>st.lv0){const u=E('h2','',`🚀 Level up! ${LOOK[S.skill][1]} is now Level ${lv}`);u.style.color='var(--leaf)';c.append(u)}
 if(p>=.7){party(30);chime([523,659,784,1047])}
 const a=E('button','pri',S.journey?'Next stop ▶':'Next sheet ▶');a.onclick=()=>{if(S.journey)playStop(P2);else{S.num++;start()}};const b=E('button','','Try this sheet again');b.onclick=start;const h=E('button','','Home');h.onclick=home;
 const r=E('div','row');r.append(a,b,h);c.append(r);m.append(c,rankCard(P2));
 const bad=st.log.filter(x=>!x.ok);
 if(bad.length){const t=E('div','card');t.append(E('h3','',`Let's look at the ${bad.length} you missed`));m.append(t);bad.forEach(x=>m.append(qReview(st.qs[x.qi],x.choice,x.ans,x.why,`Q${x.qi+1}`,x.typed,x.answer)))}}
function qReview(q,choice,ans,why,head,typed,answer){const c=E('div','card');c.append(E('b','',head));const t=E('p','');t.style.fontWeight=700;q.text.split('\n').forEach((l,k)=>{if(k)t.append(E('br'));t.append(document.createTextNode(l))});c.append(t);
 if(q.fig){const im=E('img','fig');im.src=q.fig;im.alt='Picture for this question';c.append(im)}
 if(q.typein){c.append(E('p','',`Answer given: ${typed}`));c.append(E('div','fb ok',`Right answer: ${answer}. ${why}`));return c}
 const o=E('div','opts');q.opts.forEach((op,k)=>{const b=E('button',k==ans?'ok':k==choice?'bad':'');b.disabled=true;b.append(E('span','L','abcd'[k]+')'));if(op.img){const im=E('img');im.src=op.img;im.alt='Picture '+'abcd'[k];b.append(im)}else b.append(document.createTextNode(op.text));if(k==choice)b.append(E('small','','  ← answer picked'));o.append(b)});c.append(o);
 c.append(E('div','fb ok',`Right answer: ${'abcd'[ans]}). ${why}`));return c}
async function rev(){m.innerHTML='<div class="card">Working it out…</div>';const R=await api('/api/review');m.innerHTML='';
 const c=E('div','card');c.append(E('h2','','🔎 What to work on'));R.insights.forEach(x=>{const p=E('p','',x.icon+' '+x.text);p.style.margin='8px 0';c.append(p)});m.append(c);
 if(R.misses.length){const h=E('div','card');h.append(E('h3','',`Questions to look at again (${R.misses.length})`));h.append(E('small','','Sit together, ask "why did you pick that one?" and read the reason.'));m.append(h);
  R.misses.forEach(x=>m.append(qReview(x,x.choice,x.ans,x.why,`${x.skill} · level ${x.level} · sheet ${x.num} · Q${x.qi+1} · ${x.kind} · ${x.secs}s`,x.typed,x.answer)))}}
async function prog(){P=await api('/api/progress');const A=await api('/api/profile');m.innerHTML='';const c=E('div','card');c.append(E('h2','',`${P.name}'s progress`));
 const s=E('div','stats');[[P.grade,'recent grade'],[P.sheets,'sheets done'],[P.accuracy+'%','right first try'],[P.answered,'answers given'],[P.streak+' 🔥','day streak']].forEach(([v,l])=>{const d=E('div');d.append(E('b','',v),E('span','',l));s.append(d)});c.append(s);m.append(c,profileCard(A),levelGrid(P,true),levelTotals(P),rankCard(P));
 const k=E('div','card');k.append(E('h3','','Question types (weakest first)'));
 if(!P.kinds.length)k.append(E('p','','Finish a sheet to see this.'));
 P.kinds.forEach(x=>{const pc=Math.round(100*x.right/x.total);const d=E('div');d.append(E('span','',`${x.kind}: ${x.right}/${x.total} (${pc}%)`+(x.total>=3&&pc<60?'  ← practise this':'')));const b=E('div','bar');b.append(E('i'));b.firstChild.style.width=pc+'%';b.firstChild.style.background=pc<60?'var(--coral)':pc<80?'#c77700':'var(--leaf)';d.append(b);d.style.marginBottom='10px';k.append(d)});m.append(k);
 const r=E('div','card scroll');r.append(E('h3','','Recent sheets'),table(['When','Skill','Lvl','#','Score','Grade','Type'],P.recent.map(x=>[x.date,x.skill,x.level,x.num,x.score,x.grade,x.mode])));m.append(r)}
home();
</script></body></html>"""

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    ip = socket.gethostbyname(socket.gethostname())
    backup()
    print(f"Open on this laptop:  http://localhost:{port}\nOn a tablet/phone on the same Wi-Fi:  http://{ip}:{port}\nChildren are added on this laptop's page.\nCtrl+C to stop.")
    ThreadingHTTPServer(('0.0.0.0', port), H).serve_forever()
