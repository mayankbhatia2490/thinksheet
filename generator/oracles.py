"""Independent answer checkers. Each one re-solves a question from its TEXT and options only
(never from q.why or the generator's own numbers) and returns True (keyed answer is right),
False (wrong) or None (not a kind we can re-solve from text, so not checked).
Used by qa_sweep.py. shortcut: picture questions and memory-flash questions keep their data in the
drawing, so they are not covered here; see check_pictures in qa_sweep.py for what is done instead."""
import re
from itertools import permutations

DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
WORDS = {'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6}


def _num(o):
    try: return int(str(o).strip())
    except ValueError: return None


def _val(expr):
    """Evaluate a plain arithmetic/comparison string; None if it holds anything else."""
    e = expr.replace('×', '*').replace('÷', '//').replace(' x ', ' * ').replace('=', '==').replace('≥', '>=').replace('≤', '<=')
    e = e.replace('====', '==').replace('>==', '>=').replace('<==', '<=')
    if not re.fullmatch(r'[\d\s+\-*/()=<>]+', e): return None
    try: return eval(e, {'__builtins__': {}})
    except Exception: return None


def keyed(q): return str(q.opts[q.ans]).strip()


def blank(q):
    if not q.text.startswith('Fill in the blank'): return None
    eq = q.text.split('\n')[-1]
    if '__' not in eq: return None
    good = [i for i, o in enumerate(q.opts) if _val(eq.replace('__', str(o).strip())) is True]
    return good == [q.ans]


def order(q):
    m = re.match(r'Arrange the numbers ([\d, ]+) from (smallest to greatest|greatest to smallest)', q.text)
    if not m: return None
    n = [int(x) for x in m.group(1).replace(' ', '').strip(',').split(',')]
    want = sorted(n, reverse=m.group(2).startswith('greatest'))
    good = [i for i, o in enumerate(q.opts) if [int(x) for x in str(o).replace(' ', '').split(',')] == want]
    return good == [q.ans]


def greatest(q):
    m = re.match(r'Which is the (greatest|smallest) number\?', q.text)
    if not m: return None
    n = [_num(o) for o in q.opts]
    if None in n: return None
    return n[q.ans] == (max(n) if m.group(1) == 'greatest' else min(n)) and n.count(n[q.ans]) == 1


def equiv(q):
    m = re.match(r'Which of the options will NOT give the same result as (.+)\?$', q.text)
    if not m: return None
    t = _val(m.group(1)); v = [_val(str(o)) for o in q.opts]
    if t is None or None in v: return None
    return [i for i, x in enumerate(v) if x != t] == [q.ans]


def missing(q):
    if 'in place of A' not in q.text: return None
    expr = q.text.split('\n')[-1]
    good = []
    for i, o in enumerate(q.opts):
        m = re.fullmatch(r'A = (\d)', str(o).strip())
        if not m: return None
        if _val(expr.replace('A', m.group(1))) is True: good.append(i)
    return good == [q.ans]


def story(q):
    nums = re.findall(r'\d+', q.text)
    if len(nums) != 2 or q.typein is None and False: return None
    a, b = map(int, nums)
    add = re.search(r'\b(\d+ more|finds|buys|gets|wins|picks)\b', q.text)
    sub = re.search(r'\bgives \d+ to|\beats\b|\bloses\b|\blost\b|\bspends\b|\bbreaks\b|\bpops\b', q.text)
    if bool(add) == bool(sub): return None
    return _num(keyed(q)) == (a + b if add else a - b)


def days(q):
    m = re.search(r'(Yesterday was|Tomorrow is|Today is|The day before yesterday was|The day after tomorrow is) (\w+)', q.text)
    if not m or m.group(2) not in DAYS: return None
    off = {'Yesterday was': -1, 'Tomorrow is': 1, 'Today is': 0, 'The day before yesterday was': -2, 'The day after tomorrow is': 2}[m.group(1)]
    today = (DAYS.index(m.group(2)) - off) % 7
    f = re.search(r'What day is (\d+) days? from today', q.text) or re.search(r'What day will it be in (\d+) days?', q.text)
    b = re.search(r'What day was (\d+) days? ago', q.text)
    if f: tgt = today + int(f.group(1))
    elif b: tgt = today - int(b.group(1))
    else: return None
    return keyed(q) == DAYS[tgt % 7]


def weigh(q):
    m = re.search(r'1 (\w+) weighs the same as (\d+) (\w+?)s?\. 1 \w+ weighs the same as (\d+) (\w+?)s?\. How many', q.text)
    if not m: return None
    return _num(keyed(q)) == int(m.group(2)) * int(m.group(4))


def chain(q):
    m = re.match(r'(\w+) has (\d+) (\w+)\. (\w+) has (\d+) times as many as \1\. (\w+) has (\d+) more than \4\. How many more \w+ does \6 have than \1\?', q.text)
    if not m: return None
    a, k, mo = int(m.group(2)), int(m.group(5)), int(m.group(7))
    return _num(keyed(q)) == a * k + mo - a


def consec(q):
    m = re.match(r'(\w+) (even |odd )?numbers that come one after another .*add up to (\d+)\. What is the (smallest|biggest)', q.text)
    if not m or m.group(1).lower() not in WORDS: return None
    k = WORDS[m.group(1).lower()]; step = 2 if m.group(2) else 1; s = int(m.group(3))
    for a in range(0, s + 1):
        if sum(a + step * i for i in range(k)) == s:
            return _num(keyed(q)) == (a if m.group(4) == 'smallest' else a + step * (k - 1))
    return False


def handshake(q):
    m = re.match(r'(\d+) friends meet\. Each friend shakes hands once with every other', q.text)
    if not m: return None
    n = int(m.group(1)); return _num(keyed(q)) == n * (n - 1) // 2


def remainder(q):
    m = re.match(r'What is the smallest number bigger than (\d+) that leaves (\d+) when divided by (\d+) AND leaves (\d+) when divided by (\d+)', q.text)
    if not m: return None
    n, r1, d1, r2, d2 = map(int, m.groups())
    x = n + 1
    while not (x % d1 == r1 and x % d2 == r2): x += 1
    return _num(keyed(q)) == x


def scales(q):
    m = re.match(r'(\d+) (\S) \+ (\d+) (\S) = (\d+)\s+(\d+) \S \+ (\d+) \S = (\d+)\s*\n+What is the value of (\S)\?', q.text)
    if not m: return None
    a1, s1, b1, s2, c1, a2, b2, c2, ask = m.groups(); a1, b1, c1, a2, b2, c2 = map(int, (a1, b1, c1, a2, b2, c2))
    det = a1 * b2 - a2 * b1
    if det == 0: return None
    x = (c1 * b2 - c2 * b1) / det; y = (a1 * c2 - a2 * c1) / det
    return _num(keyed(q)) == (x if ask == s1 else y)


def age(q):
    m = re.match(r'(\w+) is (\d+) years older than (\w+)\. In (\d+) years, their ages will add up to (\d+)\. How old is (\w+) now\?', q.text)
    if not m: return None
    older, d, young, y, s, who = m.group(1), int(m.group(2)), m.group(3), int(m.group(4)), int(m.group(5)), m.group(6)
    tot = s - 2 * y
    yg = (tot - d) / 2
    return _num(keyed(q)) == (yg if who == young else yg + d)


def digits(q):
    m = re.match(r'I am a 2-digit number\. My digits add up to (\d+)\. My tens digit is (\d+) (more|less) than my ones digit', q.text)
    if not m: return None
    s, d, kind = int(m.group(1)), int(m.group(2)), m.group(3)
    sol = [n for n in range(10, 100) if n // 10 + n % 10 == s and (n // 10 - n % 10) == (d if kind == 'more' else -d)]
    return sol == [_num(keyed(q))]


def counts(q):
    m = re.match(r'How many (\S+) can you find\? (.*)$', q.text, re.S)
    if m: return _num(keyed(q)) == m.group(2).split().count(m.group(1))
    m = re.match(r'How many times do you see the letter (\S)\? (.*)$', q.text, re.S)
    if m: return _num(keyed(q)) == m.group(2).split().count(m.group(1))
    return None


def series(q):
    m = re.fullmatch(r'Find the next term in the (?:series|sequence): (-?\d+), (-?\d+), (-?\d+), (-?\d+), __', q.text)
    if not m: return None
    t = list(map(int, m.groups())); d = [t[i + 1] - t[i] for i in range(3)]; nxt = set()
    if d[0] == d[1] == d[2]: nxt.add(t[3] + d[0])
    if d[1] - d[0] == d[2] - d[1]: nxt.add(t[3] + d[2] + d[1] - d[0])
    if 0 not in t[:3] and all(t[i + 1] % t[i] == 0 for i in range(3)) and len({t[i + 1] // t[i] for i in range(3)}) == 1: nxt.add(t[3] * (t[1] // t[0]))
    if t[2] - t[0] == t[1] - t[3]: nxt.add(t[2] + t[2] - t[0])
    return _num(keyed(q)) in nxt


UP = {'older', 'taller', 'heavier', 'faster', 'bigger', 'stronger', 'longer'}
TOP = {'oldest', 'tallest', 'heaviest', 'fastest', 'biggest', 'strongest', 'longest'}
ORD = {'second': 2, 'third': 3}


def ordering(q):
    """Clue puzzles that rank people: 'X is older/taller/... than Y', 'Who is the (second) oldest?'"""
    rel = re.findall(r'([A-Z][a-z]+) is (older|taller|heavier|faster|bigger|stronger|longer|younger|shorter|lighter|slower|smaller|weaker) than ([A-Z][a-z]+)', q.text)
    ask = re.search(r'Who is the (second |third )?(oldest|tallest|heaviest|fastest|biggest|strongest|longest|youngest|shortest|lightest|slowest|smallest|weakest)\?', q.text)
    if not rel or not ask: return None
    k = ORD.get((ask.group(1) or '').strip(), 1)
    people = sorted({p for a, _, b in rel for p in (a, b)})
    ans = set()
    for perm in permutations(people):          # perm[0] is the "most"
        pos = {p: i for i, p in enumerate(perm)}
        if all((pos[a] < pos[b]) == (r in UP) for a, r, b in rel):
            ans.add(perm[k - 1] if ask.group(2) in TOP else perm[len(perm) - k])
    return len(ans) == 1 and keyed(q) in ans


def arrange(q):
    rel = re.findall(r'([A-Z][a-z]+) stands to the (left|right) of ([A-Z][a-z]+)', q.text)
    ask = re.search(r'Who is standing (at the left end|at the right end|in the middle)\?', q.text)
    if not rel or not ask: return None
    people = sorted({p for a, _, b in rel for p in (a, b)})
    ans = set()
    for perm in permutations(people):
        pos = {p: i for i, p in enumerate(perm)}
        if all((pos[a] < pos[b]) == (d == 'left') for a, d, b in rel):
            n = len(perm)
            if ask.group(1) == 'in the middle' and n % 2 == 0: return None
            ans.add(perm[0] if 'left' in ask.group(1) else perm[-1] if 'right' in ask.group(1) else perm[n // 2])
    return len(ans) == 1 and keyed(q) in ans


def seating(q):
    if 'sit in a row of seats' not in q.text: return None
    ask = re.search(r'Who sits in seat (\d)\?', q.text)
    if not ask: return None
    ppl = sorted(set(re.findall(r'\b([A-Z][a-z]+)\b', q.text)) - {'Five', 'Who'} | {str(o) for o in q.opts})
    if len(ppl) != 5: return None
    n = 5; ans = set()
    for perm in permutations(ppl, n) if len(ppl) >= n else []:
        pos = {p: i + 1 for i, p in enumerate(perm)}; ok = True
        for sent in re.split(r'\.\s+', q.text):
            m = re.search(r'([A-Z][a-z]+) sits at one end', sent)
            if m and pos[m.group(1)] not in (1, n): ok = False
            m = re.search(r'([A-Z][a-z]+) sits right next to ([A-Z][a-z]+)', sent)
            if m and abs(pos[m.group(1)] - pos[m.group(2)]) != 1: ok = False
            m = re.search(r'([A-Z][a-z]+) sits somewhere to the left of ([A-Z][a-z]+)', sent)
            if m and not pos[m.group(1)] < pos[m.group(2)]: ok = False
            m = re.search(r'([A-Z][a-z]+) sits right next to both ([A-Z][a-z]+) and ([A-Z][a-z]+), in the middle', sent)
            if m and not (abs(pos[m.group(1)] - pos[m.group(2)]) == 1 and abs(pos[m.group(1)] - pos[m.group(3)]) == 1 and pos[m.group(2)] != pos[m.group(3)]): ok = False  # 'between' = right next to both, as a child reads it
            if not ok: break
        if ok: ans.add(perm[int(ask.group(1)) - 1])
    return len(ans) == 1 and keyed(q) in ans


def truth(q):
    if 'Only ONE of the three notes is true' not in q.text: return None
    notes = re.findall(r'The (\w+) box says: "The prize is (not )?in the (\w+) box\."', q.text)
    if len(notes) != 3: return None
    boxes = [n[0] for n in notes]; fits = []
    for prize in boxes:
        true = sum(((prize == tgt) != bool(neg)) for _, neg, tgt in notes)
        if true == 1: fits.append(prize)
    want = fits[0] if len(fits) == 1 else 'cannot tell'
    return keyed(q) == want


def code(q):
    m = re.match(r'In a secret code, ([A-Z]+) is written as ([A-Z]+)\. How is ([A-Z]+) written', q.text)
    if not m or len(m.group(1)) != len(m.group(2)): return None
    sh = {(ord(b) - ord(a)) % 26 for a, b in zip(m.group(1), m.group(2))}
    if len(sh) != 1: return None
    s = sh.pop()
    return keyed(q) == ''.join(chr((ord(c) - 65 + s) % 26 + 65) for c in m.group(3))


def letters(q):
    m = re.match(r'Which letter comes next\?\s+([A-Z](?:, [A-Z])+), \?', q.text)
    if not m: return None
    v = [ord(c) - 65 for c in m.group(1).split(', ')]; d = [v[i + 1] - v[i] for i in range(len(v) - 1)]
    dd = {d[i + 1] - d[i] for i in range(len(d) - 1)}
    if len(dd) != 1: return None
    return keyed(q) == chr((v[-1] + d[-1] + dd.pop()) % 26 + 65)


def series2(q):
    m = re.match(r'Find the next number:\s+([\d, ]+), \?', q.text)
    if not m: return None
    t = [int(x) for x in m.group(1).replace(' ', '').split(',')]; d = [t[i + 1] - t[i] for i in range(len(t) - 1)]; nxt = set()
    if len({d[i + 1] - d[i] for i in range(len(d) - 1)}) == 1: nxt.add(t[-1] + d[-1] + d[1] - d[0])
    for plus_first in (True, False):          # alternating +c and xm
        add = d[0::2] if plus_first else d[1::2]; mul = [t[i + 1] // t[i] if t[i] and t[i + 1] % t[i] == 0 else None for i in range(len(t) - 1)]
        mul = mul[1::2] if plus_first else mul[0::2]
        if len(set(add)) == 1 and len(set(mul)) == 1 and None not in mul:
            last_is_add = (len(d) % 2 == 0) == plus_first   # next step type
            nxt.add(t[-1] + add[0] if ((len(d) % 2 == 0) == plus_first) else t[-1] * mul[0])
    return _num(keyed(q)) in nxt if nxt else None


def unknown(q):
    m = re.match(r'(\S) \+ \1(?: \+ \1)* \+ (\d+) = (\d+)\.\s+What is \1 x (\d+)\?', q.text)
    if not m: return None
    k = len(re.findall(re.escape(m.group(1)), q.text.split('=')[0])); c, tot, mul = int(m.group(2)), int(m.group(3)), int(m.group(4))
    if (tot - c) % k: return False
    return _num(keyed(q)) == (tot - c) // k * mul


def clock_time(q):
    m = re.match(r'A film starts at (\d+):(\d+) and lasts (\d+) hours? (\d+) minutes\. At what time does it end\?', q.text)
    if not m: return None
    h, mi, dh, dm = map(int, m.groups()); tot = h * 60 + mi + dh * 60 + dm
    return keyed(q) == f"{(tot // 60 - 1) % 12 + 1}:{tot % 60:02d}"


def letter_series(q):
    m = re.match(r'Find the next term in the sequence: (\d+)([A-Z]), (\d+)([A-Z]), (\d+)([A-Z]), __', q.text)
    if not m: return None
    n = [int(m.group(i)) for i in (1, 3, 5)]; l = [ord(m.group(i)) for i in (2, 4, 6)]
    if n[1] - n[0] != n[2] - n[1] or l[1] - l[0] != l[2] - l[1]: return False
    return keyed(q) == f"{n[2] + n[2] - n[1]}{chr(l[2] + l[2] - l[1])}"


def chain2(q):
    m = re.match(r'(\w+) has (\d+) \w+\. (\w+) has (\d+) times as many as \1\. (\w+) has (\d+) more than \3\. How many \w+ do \5 and \3 have together\?', q.text)
    if not m: return None
    a, k, mo = int(m.group(2)), int(m.group(4)), int(m.group(6)); y = a * k
    return _num(keyed(q)) == y + mo + y


def days2(q):
    m = re.search(r'(Yesterday was|Tomorrow is|Today is|The day before yesterday was|The day after tomorrow is) (\w+)', q.text)
    f = re.search(r'What day (?:is|was|will it be) (the day after tomorrow|tomorrow|yesterday|the day before yesterday|today)\?', q.text)
    if not m or not f or m.group(2) not in DAYS: return None
    off = {'Yesterday was': -1, 'Tomorrow is': 1, 'Today is': 0, 'The day before yesterday was': -2, 'The day after tomorrow is': 2}
    tgt = {'the day after tomorrow': 2, 'tomorrow': 1, 'today': 0, 'yesterday': -1, 'the day before yesterday': -2}
    return keyed(q) == DAYS[(DAYS.index(m.group(2)) - off[m.group(1)] + tgt[f.group(1)]) % 7]


def grams(q):
    m = re.search(r'1 \w+ weighs the same as (\d+) \w+\. 1 \w+ weighs the same as (\d+) \w+\. 1 \w+ weighs (\d+) grams\. How many grams', q.text)
    if not m: return None
    return _num(keyed(q)) == int(m.group(1)) * int(m.group(2)) * int(m.group(3))


def twostep(q):
    m = re.match(r'(\w+) has (\d+) boxes with (\d+) \w+ in each box\. \1 gives (\d+) \w+ to \w+ and then buys (\d+) more\.', q.text)
    if not m: return None
    n, k, g, b = map(int, m.groups()[1:])
    return _num(keyed(q)) == n * k - g + b


def alt_series(q):
    m = re.match(r'Find the missing number:\s+([\d, ]+), \?', q.text)
    if not m: return None
    t = [int(x) for x in m.group(1).replace(' ', '').split(',')]; o, e = t[0::2], t[1::2]
    if len(o) < 3 or len(e) < 3: return None
    do, de = o[1] - o[0], e[1] - e[0]
    if any(o[i + 1] - o[i] != do for i in range(len(o) - 1)) or any(e[i + 1] - e[i] != de for i in range(len(e) - 1)): return None
    nxt = e[-1] + de if len(t) % 2 == 1 else o[-1] + do
    return _num(keyed(q)) == nxt


def arrange2(q):
    rel = re.findall(r'([A-Z][a-z]+) stands to the (left|right) of ([A-Z][a-z]+)', q.text)
    ask = re.search(r'Who is standing (second|third) from the (left|right)\?', q.text)
    if not rel or not ask: return None
    people = sorted({p for a, _, b in rel for p in (a, b)}); k = ORD[ask.group(1)]; ans = set()
    for perm in permutations(people):
        pos = {p: i for i, p in enumerate(perm)}
        if all((pos[a] < pos[b]) == (d == 'left') for a, d, b in rel): ans.add(perm[k - 1] if ask.group(2) == 'left' else perm[-k])
    return len(ans) == 1 and keyed(q) in ans


def middle(q):
    rel = re.findall(r'([A-Z][a-z]+) is (older|taller|heavier|faster) than ([A-Z][a-z]+)', q.text)
    if not rel or 'Who is in the middle?' not in q.text: return None
    people = sorted({p for a, _, b in rel for p in (a, b)}); ans = set()
    for perm in permutations(people):
        pos = {p: i for i, p in enumerate(perm)}
        if all(pos[a] < pos[b] for a, _, b in rel): ans.add(perm[len(perm) // 2])
    return len(people) % 2 == 1 and len(ans) == 1 and keyed(q) in ans


def days_ago(q):
    m = re.match(r'(\d+) days ago was (\w+)\. What day will it be (\d+) days from today\?', q.text)
    if not m or m.group(2) not in DAYS: return None
    return keyed(q) == DAYS[(DAYS.index(m.group(2)) + int(m.group(1)) + int(m.group(3))) % 7]


def chain4(q):
    m = re.match(r'(\w+) has (\d+) marbles\. (\w+) has (\d+) times as many as \1\. (\w+) has (\d+) more than \3\. (\w+) has (\d+) fewer than \5\. How many marbles do all four have altogether\?', q.text)
    if not m: return None
    a = int(m.group(2)); b = a * int(m.group(4)); c = b + int(m.group(6)); d = c - int(m.group(8))
    return _num(keyed(q)) == a + b + c + d


def pair_letters(q):
    m = re.match(r'Which pair of letters comes next\?\s+((?:[A-Z]{2}, ){4})\?', q.text)
    if not m: return None
    prs = [p for p in m.group(1).replace(' ', '').split(',') if p]
    f = [ord(p[0]) for p in prs]; g = [ord(p[1]) for p in prs]
    df = [f[i + 1] - f[i] for i in range(3)]; dg = [g[i + 1] - g[i] for i in range(3)]
    if df[1] - df[0] != df[2] - df[1] or len(set(dg)) != 1: return None
    return keyed(q) == chr(f[-1] + df[-1] + df[1] - df[0]) + chr(g[-1] + dg[0])


def truth4(q):
    if 'Only ONE of the' not in q.text: return None
    notes = re.findall(r'The (\w+) box says: "The prize is (not )?in the (\w+) box\."', q.text)
    if len(notes) < 3: return None
    fits = [p for p in [n[0] for n in notes] if sum(((p == t) != bool(neg)) for _, neg, t in notes) == 1]
    return keyed(q) == (fits[0] if len(fits) == 1 else 'cannot tell')


CHECKS = [blank, order, greatest, equiv, missing, story, days, days2, weigh, grams, chain, chain2, consec, handshake, remainder, scales, age, digits, counts, series, letter_series, series2, ordering, arrange, arrange2, middle, seating, truth, truth4, code, letters, pair_letters, unknown, clock_time, twostep, alt_series, days_ago, chain4]


def check(q):
    """(name, ok) for the first checker that recognises q, else (None, None)."""
    for f in CHECKS:
        r = f(q)
        if r is not None: return f.__name__, bool(r)
    return None, None
