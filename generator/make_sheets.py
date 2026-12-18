"""Thinksheet generator: 10 MCQs per sheet, 3 skills (Numerical, Analytical, Visual) + Mixed.
Same layout as the downloaded Logiqids sheets (A4, Q1-Q10, a-d in 2 columns, picture questions),
plus a separate answer key with explanations.  Usage:
  python make_sheets.py --skill all --start 1 --count 5 --level 2 --out ../new_sheets
  python make_sheets.py --selftest
"""
import argparse, difflib, itertools, math, os, random, re, threading
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

W, H = A4
M = 40
COL = [colors.HexColor(h) for h in ('#e53935', '#1e88e5', '#43a047', '#fdd835', '#fb8c00', '#8e24aa')]
CNAME = ['red', 'blue', 'green', 'yellow', 'orange', 'purple']
LET = 'abcd'


class Q:
    def __init__(s, text, opts, ans, why, fig=None, fig_h=0, od=None, opt_h=0, opt_w=0):
        s.text, s.opts, s.ans, s.why = text, opts, ans, why
        s.fig, s.fig_h, s.od, s.opt_h, s.opt_w = fig, fig_h, od, opt_h, opt_w


def mc(rng, correct, wrongs):
    """Shuffle correct + 3 distinct wrongs; returns (options, answer index)."""
    items = [correct]
    for w in wrongs:
        if w not in items:
            items.append(w)
    assert len(items) >= 4, (correct, wrongs)
    items = items[:4]
    order = list(range(4)); rng.shuffle(order)
    return [items[i] for i in order], order.index(0)


def pick3(rng, ans, cands):
    """Order wrong numbers so the first three have a random number below the answer (0-3) and the rest above:
    the right answer is then equally likely to be the smallest, the biggest or in between."""
    cands = [x for x in dict.fromkeys(cands) if x != ans]
    below, above = [x for x in cands if x < ans], [x for x in cands if x > ans]
    rng.shuffle(below); rng.shuffle(above)
    ks = [k for k in range(4) if len(below) >= k and len(above) >= 3 - k]
    if not ks:
        rng.shuffle(cands); return cands
    k = rng.choice(ks)
    return below[:k] + above[:3 - k] + below[k:] + above[3 - k:]


def nums_near(rng, ans, spread=(1, 2, 3, 10, 5), lo=0):
    return pick3(rng, ans, [ans + d * s for d in spread for s in (1, -1) if ans + d * s >= lo])


# ---------- drawing helpers ----------
def shape(c, k, cx, cy, r, col, rot=0):
    c.saveState(); c.translate(cx, cy); c.rotate(rot)
    c.setFillColor(col); c.setStrokeColor(colors.black); c.setLineWidth(1)
    if k == 0:
        c.circle(0, 0, r, 1, 1)
    else:
        if k == 1: pts = [(-r, -r), (r, -r), (r, r), (-r, r)]
        elif k == 2: pts = [(0, r), (-r, -r * .8), (r, -r * .8)]
        elif k == 3:
            pts = [((r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5),
                    (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5)) for i in range(10)]
        elif k == 4: pts = [(0, r * 1.15), (-r * .8, 0), (0, -r * 1.15), (r * .8, 0)]
        else: pts = [(r * math.cos(i * math.pi / 3), r * math.sin(i * math.pi / 3)) for i in range(6)]
        p = c.beginPath(); p.moveTo(*pts[0])
        for q in pts[1:]: p.lineTo(*q)
        p.close(); c.drawPath(p, 1, 1)
    c.restoreState()


def poly(c, n, cx, cy, r, col):
    c.setFillColor(col); c.setStrokeColor(colors.black); c.setLineWidth(1.2)
    p = c.beginPath()
    for i in range(n):
        a = 2 * math.pi * i / n + math.pi / 2
        (p.moveTo if i == 0 else p.lineTo)(cx + r * math.cos(a), cy + r * math.sin(a))
    p.close(); c.drawPath(p, 1, 1)


def cell(c, x, y, w, h, s):
    """s = (kind, color, count, rot)"""
    kind, col, n, rot = s
    pos = {1: [(.5, .5)], 2: [(.3, .5), (.7, .5)], 3: [(.5, .7), (.3, .3), (.7, .3)],
           4: [(.3, .7), (.7, .7), (.3, .3), (.7, .3)]}[n]
    r = min(w, h) * (.3 if n == 1 else .17)
    for px, py in pos: shape(c, kind, x + w * px, y + h * py, r, COL[col], rot)


def qmark(c, x, y, w, h):
    c.setStrokeColor(colors.grey); c.setDash(3, 3); c.rect(x + 2, y + 2, w - 4, h - 4); c.setDash()
    c.setFillColor(colors.black); c.setFont('Helvetica-Bold', min(w, h) * .6)
    c.drawCentredString(x + w / 2, y + h * .25, '?')


def frame(c, x, y, w, h):
    c.setStrokeColor(colors.black); c.setLineWidth(1.5); c.rect(x, y, w, h); c.setLineWidth(1)


def grid(c, x, y, w, h, g):
    n = len(g); s = min(w, h) / n
    ox, oy = x + (w - s * n) / 2, y + (h - s * n) / 2
    for r in range(n):
        for k in range(n):
            v = g[r][k]
            c.setFillColor(colors.white if v == 0 else COL[v - 1]); c.setStrokeColor(colors.black)
            c.rect(ox + k * s, oy + (n - 1 - r) * s, s, s, 1, 1)


def apple(c, cx, cy, r):
    c.setStrokeColor(colors.black); c.setFillColor(COL[0]); c.circle(cx, cy, r, 1, 1)
    c.setFillColor(COL[2]); c.ellipse(cx - 1, cy + r - 2, cx + r * .8, cy + r + 3, 1, 0)


def dice(c, x, y, s, v, letter=None):
    c.setStrokeColor(colors.black); c.setFillColor(colors.white); c.roundRect(x, y, s, s, 6, 1, 1)
    L, Mid, R = .25, .5, .75
    pips = {1: [(Mid, Mid)], 2: [(L, R), (R, L)], 3: [(L, R), (Mid, Mid), (R, L)],
            4: [(L, L), (L, R), (R, L), (R, R)], 5: [(L, L), (L, R), (Mid, Mid), (R, L), (R, R)],
            6: [(L, L), (L, Mid), (L, R), (R, L), (R, Mid), (R, R)]}[v]
    c.setFillColor(COL[2])
    for px, py in pips: c.circle(x + s * px, y + s * py, s * .09, 1, 1)
    if letter:
        c.setFillColor(colors.black); c.setFont('Times-Bold', 12); c.drawCentredString(x + s / 2, y - 14, letter)


def abacus(c, x, y, w, h, digits):
    c.setStrokeColor(colors.black); c.setFillColor(colors.HexColor('#f5e6c8')); c.rect(x, y, w, h, 1, 1)
    n = len(digits); lab = ['H', 'T', 'O'][3 - n:]
    for i, d in enumerate(digits):
        rx = x + w * (i + .5) / n
        c.setLineWidth(3); c.line(rx, y + 16, rx, y + h - 6); c.setLineWidth(1)
        c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 11); c.drawCentredString(rx, y + 3, lab[i])
        for b in range(d):
            c.setFillColor(COL[i % 2 + 1] if n < 3 else COL[(i + 1) % 3 + 1]); c.setStrokeColor(colors.black)
            c.circle(rx, y + 26 + b * 10.5, 5, 1, 1)


# ---------- NUMERICAL ----------
def n_same(rng, lv):
    tens = rng.random() < .5; d = rng.randint(1, 9)
    num = (lambda dd, o: dd * 10 + o) if tens else (lambda dd, o: o * 10 + dd)
    place = "ten's" if tens else "one's"
    def same(): return tuple(sorted(num(d, o) for o in rng.sample(range(1, 10), 3)))
    def mixed():
        while True:
            ds = [rng.randint(1, 9) for _ in range(3)]
            t = tuple(num(x, rng.randint(1, 9)) for x in ds)
            if len(set(ds)) > 1 and len(set(t)) == 3: return t
    f = lambda t: ', '.join(map(str, t))
    opts, a = mc(rng, f(same()), [f(mixed()) for _ in range(12)])
    return Q(f"Which option has all the numbers with the same digit at {place} place?", opts, a,
             f"Only one group has the digit {d} at the {place} place in every number.")


def n_series(rng, lv):
    if lv >= 3 and rng.random() < .4:
        n0 = rng.randint(14, 30); st = rng.choice([2, 3])
        ls = ord('Z')
        t = [f"{n0 - st * i}{chr(ls - st * i)}" for i in range(4)]
        n, l = n0 - st * 3, ls - st * 3
        corr = f"{n}{chr(l)}"
        wr = [f"{n}{chr(l + 1)}", f"{n + st}{chr(l)}", f"{n - st}{chr(l - 1)}", f"{n + 1}{chr(l - 1)}"]
        opts, a = mc(rng, corr, wr)
        return Q("Find the next term in the sequence: " + ', '.join(t[:3]) + ", __", opts, a,
                 f"Numbers go down by {st} and letters skip {st - 1} back: next is {corr}.")
    kind = rng.choice(['add', 'sub', 'grow', 'dbl'] if lv >= 2 else ['add', 'sub'])
    if kind == 'add': s = rng.randint(2, 5 if lv == 1 else 9); b = rng.randint(1, 20); t = [b + s * i for i in range(5)]; step = s
    elif kind == 'sub': s = rng.randint(2, 5 if lv == 1 else 9); b = rng.randint(40, 70); t = [b - s * i for i in range(5)]; step = s
    elif kind == 'grow': d = rng.randint(1, 3); b = rng.randint(1, 10); t = [b]; [t.append(t[-1] + d + i) for i in range(4)]; step = d + 4
    else: b = rng.randint(1, 4); t = [b * 2 ** i for i in range(5)]; step = t[-1]
    corr = t[4]
    opts, a = mc(rng, corr, nums_near(rng, corr, (1, 2, step), 1))
    why = {'add': f"Add {step} each time", 'sub': f"Subtract {step} each time",
           'grow': "The jump grows by 1 each time", 'dbl': "Each number doubles"}[kind]
    return Q("Find the next term in the series: " + ', '.join(map(str, t[:4])) + ", __", [str(o) for o in opts], a,
             f"{why}: next is {corr}.")


def n_odd(rng, lv):
    hi = {1: 50, 2: 99, 3: 199}[lv]
    rules = [('odd numbers', lambda x: x % 2 == 1), ('even numbers', lambda x: x % 2 == 0),
             ('multiples of 5', lambda x: x % 5 == 0), ('multiples of 10', lambda x: x % 10 == 0)]
    ri = rng.randrange(4); name, ok = rules[ri]
    pool_ok = [x for x in range(10, hi) if ok(x)]
    if name == 'odd numbers': pool_bad = [x for x in range(10, hi) if x % 2 == 0]
    elif name == 'even numbers': pool_bad = [x for x in range(10, hi) if x % 2 == 1]
    else: pool_bad = [x for x in range(10, hi) if not ok(x) and x % 2 == 1]
    g = lambda p: ', '.join(map(str, sorted(rng.sample(p, 3))))
    good = [g(pool_ok) for _ in range(3)]
    if len(set(good)) < 3: return n_odd(rng, lv)
    bad = g(pool_bad)
    ends = {'odd numbers': '1, 3, 5, 7 or 9', 'even numbers': '0, 2, 4, 6 or 8', 'multiples of 5': '0 or 5', 'multiples of 10': '0'}[name]
    opts, a = mc(rng, bad, good)
    return Q("Find the odd one out", opts, a, f"The other groups are all {name}; {bad} is not. Check the last digit: {name} end in {ends}.")


def n_abacus(rng, lv):
    nd = 3 if lv >= 3 else 2
    ds = [rng.randint(1, 8)] + [rng.randint(1, 9) for _ in range(nd - 1)]
    val = int(''.join(map(str, ds)))
    wr = [int(''.join(map(str, ds[::-1])))] + nums_near(rng, val, (1, 10, 100), 1)
    opts, a = mc(rng, val, [w for w in wr if w != val])
    lab = ['hundreds', 'tens', 'ones'][3 - nd:]
    return Q("Write the number shown by the abacus", [str(o) for o in opts], a,
             "Beads: " + ', '.join(f"{d} {l}" for d, l in zip(ds, lab)) + f" = {val}.",
             fig=lambda c, x, y, w, h: abacus(c, x, y + 4, 60 * nd + 20, h - 8, ds), fig_h=130)


def n_missing(rng, lv):
    while True:
        L = rng.randint(30, 90); u = rng.randint(0, 9); op = rng.choice('<>')
        ok = lambda A: (L > A * 10 + u) if op == '>' else (L < A * 10 + u)
        good = [A for A in range(1, 10) if ok(A)]; bad = [A for A in range(1, 10) if not ok(A)]
        if good and len(bad) >= 3: break
    A = rng.choice(good); rng.shuffle(bad)
    opts, a = mc(rng, f"A = {A}", [f"A = {b}" for b in bad])
    return Q(f"Which number should come in place of A so that the below is true?\n{L} {op} A{u}", opts, a,
             f"'{L} {op} A{u}' means A{u} is {'smaller' if op == '>' else 'bigger'} than {L}. Put {A} in place of A: you get {A}{u}, which is {'smaller' if op == '>' else 'bigger'}. The other choices do not work.")


def n_equiv(rng, lv):
    hi = {1: 15, 2: 30, 3: 90}[lv]
    s = rng.randint(8, hi); sub = rng.random() < .4
    if sub:
        s = rng.randint(3, hi // 2)
        pairs = [(s + k, k) for k in rng.sample(range(1, hi // 2), 5)]
        f = lambda p: f"{p[0]} - {p[1]}"; wrong = (s + 1 + rng.randint(0, 2), 1)
        target = pairs.pop(0)
    else:
        pairs = [(k, s - k) for k in rng.sample(range(1, s), min(5, s - 1))]
        k0 = rng.randint(1, s - 1)
        f = lambda p: f"{p[0]} + {p[1]}"; wrong = (k0, max(1, s - k0 + rng.choice([-2, -1, 1, 2])))
        target = pairs.pop(0)
    if len(pairs) < 3: return n_equiv(rng, lv)
    wrong_s = sum(wrong) if not sub else wrong[0] - wrong[1]
    if wrong_s == s: return n_equiv(rng, lv)
    opts, a = mc(rng, f(wrong), [f(p) for p in pairs[:3]])
    return Q(f"Which of the options will NOT give the same result as {f(target)}?", opts, a,
             f"{f(target)} = {s}, and so do the other choices. But {f(wrong)} = {wrong_s}, so it is the different one.")


def n_dice(rng, lv):
    for _ in range(100):
        v = [rng.randint(1, 6) for _ in range(6)]; ls = 'PQRSTU'
        pr = list(itertools.combinations(range(6), 2))
        good = [p for p in pr if v[p[0]] + v[p[1]] == 7]; bad = [p for p in pr if v[p[0]] + v[p[1]] != 7]
        if good: break
    g = rng.choice(good); rng.shuffle(bad)
    f = lambda p: f"{ls[p[0]]} and {ls[p[1]]}"
    opts, a = mc(rng, f(g), [f(b) for b in bad])

    def fig(c, x, y, w, h):
        for i in range(6):
            dice(c, x + 10 + (i % 3) * 60, y + h - 50 - (i // 3) * 62, 44, v[i], ls[i])
    return Q("Which two dice add up to 7?", opts, a, f"{ls[g[0]]} shows {v[g[0]]} and {ls[g[1]]} shows {v[g[1]]}: {v[g[0]]} + {v[g[1]]} = 7. The other choices do not make 7.", fig=fig, fig_h=135)


def n_objects(rng, lv):
    sub = lv >= 2 and rng.random() < .5
    hi = {1: 8, 2: 12, 3: 18}[lv]
    a_, b_ = rng.randint(3, hi), rng.randint(2, hi // 2 + 1)
    if sub and b_ >= a_: b_ = a_ - 1
    ans = a_ - b_ if sub else a_ + b_

    def fig(c, x, y, w, h):
        def row(n, x0, y0, cross=0):
            for i in range(n):
                cx, cy = x0 + (i % 10) * 22, y0 - (i // 10) * 22
                apple(c, cx, cy, 8)
                if i >= n - cross:
                    c.setStrokeColor(colors.black); c.setLineWidth(2)
                    c.line(cx - 8, cy - 8, cx + 8, cy + 8); c.line(cx - 8, cy + 8, cx + 8, cy - 8); c.setLineWidth(1)
        if sub: row(a_, x + 14, y + h - 14, b_)
        else:
            row(a_, x + 14, y + h - 14)
            c.setFont('Helvetica-Bold', 22); c.setFillColor(colors.black); c.drawString(x + 250, y + h - 22, '+')
            row(b_, x + 280, y + h - 14)
    txt = (f"There are {a_} apples. The crossed ones are taken away. How many apples are left?" if sub
           else "How many apples are there in all?")
    opts, aidx = mc(rng, ans, nums_near(rng, ans, (1, 2, 3), 0))
    return Q(txt, [str(o) for o in opts], aidx,
             f"{a_} - {b_} = {ans}." if sub else f"{a_} + {b_} = {ans}.", fig=fig, fig_h=55 if a_ + b_ < 25 and not sub else 70)


def n_tens_ones(rng, lv):
    t, o = rng.randint(1, 9 if lv < 3 else 19), rng.randint(1, 9)
    while o == t: o = rng.randint(1, 9)
    n = t * 10 + o
    f = lambda t_, o_, n_: f"{t_} tens {o_} ones = {n_}"
    wr = [f(t, o, o * 10 + t), f(t, o, n + 10), f(t, o, n - 1), f(o, t, n)]
    opts, a = mc(rng, f(t, o, n), [w for w in wr if w != f(t, o, n)])
    return Q("Which of these is correctly matched?", opts, a, f"{t} tens = {t * 10}, plus {o} ones = {n}.")


def n_blank(rng, lv):
    hi = {1: 10, 2: 30, 3: 90}[lv]
    t = rng.randint(6, hi + 6); x = rng.randint(2, t - 2); y = t - x
    if rng.random() < .5: txt, ans = f"{y} + __ = {t}", x
    else: txt, ans = f"__ + {x} = {t}", y
    opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 10), 1))
    return Q("Fill in the blank.\n" + txt, [str(o) for o in opts], a, f"The two parts make {t}. Take away the part you know: {t} - {t - ans} = {ans}.")


def n_greatest(rng, lv):
    hi = {1: 60, 2: 200, 3: 999}[lv]
    ns = rng.sample(range(10, hi), 4); big = rng.random() < .5
    ans = max(ns) if big else min(ns)
    opts, a = mc(rng, str(ans), [str(x) for x in ns if x != ans])
    return Q(f"Which is the {'greatest' if big else 'smallest'} number?", opts, a,
             f"Compare tens first: {ans} is the {'largest' if big else 'smallest'}.")


# ---------- ANALYTICAL ----------
def seq_variants(rng, ans, excl=()):
    k, col, n, rot = ans
    cand = [(kk, col, n, rot) for kk in range(5) if kk != k] + [(k, cc, n, rot) for cc in range(6) if cc != col]
    cand += [(k, col, nn, rot) for nn in range(1, 5) if nn != n] if k != 2 or n != 1 else []
    if k == 2: cand += [(k, col, n, r) for r in (0, 90, 180, 270) if r != rot]
    cand = [x for x in cand if x != ans]; rng.shuffle(cand)
    return cand


def a_seq(rng, lv):
    kinds = rng.sample(range(5), 3); cols = rng.sample(range(6), 3)
    t = rng.choice(['alt', 'abc', 'aab', 'grow', 'rot'] if lv > 1 else ['alt', 'abc', 'grow'])
    if t == 'alt': seq = [(kinds[i % 2], cols[i % 2], 1, 0) for i in range(6)]; why = "A B pattern repeats."
    elif t == 'abc': seq = [(kinds[i % 3], cols[i % 3], 1, 0) for i in range(6)]; why = "A B C pattern repeats."
    elif t == 'aab': seq = [(kinds[(0, 0, 1)[i % 3]], cols[(0, 0, 1)[i % 3]], 1, 0) for i in range(6)]; why = "A A B pattern repeats."
    elif t == 'grow': seq = [(kinds[0], cols[0], i + 1, 0) for i in range(4)]; why = "One more shape each time."
    else: seq = [(2, cols[0], 1, 90 * i % 360) for i in range(5)]; why = "The triangle turns a quarter-turn each time."
    shown, ans = seq[:-1], seq[-1]
    opts, a = mc(rng, ans, seq_variants(rng, ans))

    def fig(c, x, y, w, h):
        s = min(62, (w - 10) / (len(shown) + 1)); x0 = x
        for i, sp in enumerate(shown): c.setStrokeColor(colors.lightgrey); c.rect(x0 + i * s, y + 4, s, s); cell(c, x0 + i * s, y + 4, s, s, sp)
        qmark(c, x0 + len(shown) * s, y + 4, s, s)
    return Q("Find the image which will complete the sequence?", opts, a, why, fig=fig, fig_h=72,
             od=lambda c, x, y, w, h, sp: cell(c, x, y, w, h, sp), opt_h=56, opt_w=70)


ODD_WORDS = [('Apple', 'Banana', 'Mango', 'Grapes', 'fruits'), ('Dog', 'Cat', 'Cow', 'Horse', 'animals'),
             ('Car', 'Bus', 'Train', 'Bike', 'vehicles'), ('Red', 'Blue', 'Green', 'Pink', 'colours'),
             ('Hand', 'Leg', 'Eye', 'Nose', 'body parts'), ('Chair', 'Table', 'Bed', 'Sofa', 'furniture'),
             ('Milk', 'Water', 'Juice', 'Tea', 'drinks'), ('Sparrow', 'Crow', 'Parrot', 'Eagle', 'birds'),
             ('Spoon', 'Fork', 'Plate', 'Bowl', 'things for eating'), ('Rose', 'Lily', 'Lotus', 'Tulip', 'flowers'),
             ('Carrot', 'Potato', 'Onion', 'Tomato', 'vegetables'), ('Shirt', 'Pants', 'Socks', 'Frock', 'clothes')]


# Harder word sets for levels 2 and 3: the groups are closer together and the rule takes more thought.
ODD_HARD = {
    2: [('Cow', 'Goat', 'Sheep', 'Lion', 'Cows, goats and sheep live on farms; a lion is a wild animal.'),
        ('Car', 'Bus', 'Truck', 'Boat', 'A car, a bus and a truck travel on roads; a boat travels on water.'),
        ('Rose', 'Lily', 'Tulip', 'Mango', 'Rose, lily and tulip are flowers; a mango is a fruit.'),
        ('Apple', 'Mango', 'Banana', 'Carrot', 'Apple, mango and banana are fruits; a carrot is a vegetable.'),
        ('Eye', 'Ear', 'Nose', 'Knee', 'Eyes, ears and a nose are on your face; a knee is on your leg.'),
        ('Pencil', 'Pen', 'Crayon', 'Ruler', 'You write with a pencil, pen or crayon; a ruler is for measuring.'),
        ('Monday', 'Friday', 'Sunday', 'March', 'Monday, Friday and Sunday are days; March is a month.'),
        ('Circle', 'Triangle', 'Square', 'Cube', 'Circle, triangle and square are flat shapes; a cube is solid.'),
        ('Shirt', 'Trousers', 'Jacket', 'Pillow', 'You wear a shirt, trousers and a jacket; you sleep on a pillow.'),
        ('Hen', 'Duck', 'Parrot', 'Rabbit', 'A hen, a duck and a parrot are birds; a rabbit is not.'),
        ('Hammer', 'Saw', 'Screwdriver', 'Spoon', 'A hammer, a saw and a screwdriver are tools for building; a spoon is for eating.'),
        ('Drum', 'Guitar', 'Flute', 'Radio', 'You play a drum, a guitar and a flute; a radio only plays sound back.')],
    3: [('Whale', 'Dolphin', 'Seal', 'Shark', 'Whales, dolphins and seals breathe air; a shark is a fish and breathes in water.'),
        ('Penguin', 'Ostrich', 'Emu', 'Parrot', 'Penguins, ostriches and emus cannot fly; a parrot can.'),
        ('Bat', 'Eagle', 'Butterfly', 'Penguin', 'A bat, an eagle and a butterfly can fly; a penguin cannot.'),
        ('Potato', 'Carrot', 'Radish', 'Tomato', 'Potatoes, carrots and radishes grow under the ground; tomatoes grow above it.'),
        ('Water', 'Milk', 'Juice', 'Ice', 'Water, milk and juice are liquids; ice is solid.'),
        ('Inch', 'Metre', 'Mile', 'Kilogram', 'Inch, metre and mile measure length; a kilogram measures weight.'),
        ('Spider', 'Scorpion', 'Tick', 'Ant', 'Spiders, scorpions and ticks have eight legs; an ant has six.'),
        ('January', 'March', 'May', 'June', 'January, March and May have 31 days; June has 30.'),
        ('Square', 'Rectangle', 'Rhombus', 'Triangle', 'A square, a rectangle and a rhombus have four sides; a triangle has three.'),
        ('Two', 'Four', 'Eight', 'Nine', 'Two, four and eight are even numbers; nine is odd.'),
        ('Sun', 'Candle', 'Torch', 'Moon', 'The sun, a candle and a torch make their own light; the moon only reflects light.'),
        ('Earth', 'Mars', 'Venus', 'Sun', 'Earth, Mars and Venus are planets; the sun is a star.')]}
ANALOGY_HARD = {
    2: [('Cow', 'Calf', 'Dog', 'Puppy', ['Kitten', 'Cub', 'Foal'], 'A calf is a baby cow, and a puppy is a baby dog.'),
        ('Pen', 'Write', 'Knife', 'Cut', ['Wash', 'Draw', 'Stir'], 'A pen is used to write, and a knife is used to cut.'),
        ('Glove', 'Hand', 'Sock', 'Foot', ['Shoe', 'Head', 'Knee'], 'A glove is worn on the hand, and a sock on the foot.'),
        ('Bee', 'Hive', 'Horse', 'Stable', ['Nest', 'Den', 'Kennel'], 'A bee lives in a hive, and a horse in a stable.'),
        ('Page', 'Book', 'Petal', 'Flower', ['Leaf', 'Garden', 'Stem'], 'A page is part of a book, and a petal is part of a flower.'),
        ('Doctor', 'Hospital', 'Teacher', 'School', ['Lesson', 'Pupil', 'Office'], 'A doctor works in a hospital, and a teacher in a school.'),
        ('Bird', 'Nest', 'Dog', 'Kennel', ['Hive', 'Web', 'Stable'], 'A bird sleeps in a nest, and a dog in a kennel.'),
        ('Eye', 'See', 'Ear', 'Hear', ['Smell', 'Taste', 'Talk'], 'We see with our eyes, and hear with our ears.'),
        ('Day', 'Night', 'Summer', 'Winter', ['Rain', 'Month', 'Morning'], 'Night is the opposite of day, and winter is the opposite of summer.'),
        ('Baker', 'Bread', 'Tailor', 'Clothes', ['Shoes', 'Cake', 'Shop'], 'A baker makes bread, and a tailor makes clothes.'),
        ('Car', 'Garage', 'Aeroplane', 'Hangar', ['Station', 'Harbour', 'Road'], 'A car is kept in a garage, and an aeroplane in a hangar.'),
        ('Cup', 'Tea', 'Bowl', 'Soup', ['Spoon', 'Plate', 'Fork'], 'A cup holds tea, and a bowl holds soup.')],
    3: [('Finger', 'Hand', 'Toe', 'Foot', ['Leg', 'Nail', 'Shoe'], 'A finger is part of a hand, and a toe is part of a foot.'),
        ('Thermometer', 'Temperature', 'Clock', 'Time', ['Hand', 'Number', 'Alarm'], 'A thermometer measures temperature, and a clock measures time.'),
        ('Metre', 'Length', 'Kilogram', 'Weight', ['Height', 'Heavy', 'Scale'], 'A metre is a unit of length, and a kilogram is a unit of weight.'),
        ('Caterpillar', 'Butterfly', 'Tadpole', 'Frog', ['Fish', 'Egg', 'Pond'], 'A caterpillar grows into a butterfly, and a tadpole grows into a frog.'),
        ('Island', 'Water', 'Oasis', 'Desert', ['Camel', 'Forest', 'River'], 'An island has water all around it, and an oasis has desert all around it.'),
        ('Author', 'Book', 'Composer', 'Music', ['Piano', 'Singer', 'Stage'], 'An author writes books, and a composer writes music.'),
        ('Petrol', 'Car', 'Food', 'Body', ['Plate', 'Kitchen', 'Hunger'], 'Petrol gives a car its energy, and food gives the body its energy.'),
        ('Judge', 'Court', 'Chef', 'Kitchen', ['Food', 'Apron', 'Recipe'], 'A judge works in a court, and a chef in a kitchen.'),
        ('Fin', 'Fish', 'Wing', 'Bird', ['Feather', 'Nest', 'Air'], 'A fish moves with its fins, and a bird with its wings.'),
        ('Wool', 'Sheep', 'Silk', 'Silkworm', ['Cotton', 'Goat', 'Cloth'], 'Wool comes from a sheep, and silk from a silkworm.'),
        ('Century', 'Years', 'Week', 'Days', ['Months', 'Hours', 'Year'], 'A century is made of years, and a week is made of days.'),
        ('Triangle', 'Three', 'Hexagon', 'Six', ['Five', 'Eight', 'Four'], 'A triangle has three sides, and a hexagon has six.')]}

def a_odd_words(rng, lv):
    if lv >= 2:
        g1, g2, g3, bad, why = rng.choice(ODD_HARD[min(lv, 3)])
        opts, a = mc(rng, bad, [g1, g2, g3])
        return Q("Find the odd one out?", opts, a, why)
    c1, c2 = rng.sample(ODD_WORDS, 2)
    good = rng.sample(c1[:4], 3); bad = rng.choice(c2[:4])
    opts, a = mc(rng, bad, good)
    return Q("Find the odd one out?", opts, a, f"{', '.join(good)} are {c1[4]}; {bad} is not.")


def a_series(rng, lv):
    k = rng.choice(['add', 'grow', 'dbl', 'alt'] if lv >= 2 else ['add', 'grow'])
    if k == 'add': s = rng.randint(2, 6); b = rng.randint(1, 15); t = [b + s * i for i in range(5)]; why = f"Add {s} each time."
    elif k == 'grow': b = rng.randint(1, 8); t = [b]; [t.append(t[-1] + i + 1) for i in range(4)]; why = "Add 1, then 2, then 3, then 4."
    elif k == 'dbl': b = rng.randint(1, 3); t = [b * 3 ** i for i in range(5)]; why = "Multiply by 3 each time."
    else: a1, a2 = rng.randint(2, 9), rng.randint(20, 40); t = [a1, a2, a1 + 2, a2 - 2, a1 + 4]; why = "Two patterns mixed: +2 and -2."
    ans = t[4]
    opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3), 0))
    return Q("Find the next term in the series: " + ', '.join(map(str, t[:4])) + ", __", [str(o) for o in opts], a, f"{why} Next: {ans}.")


def a_symbol(rng, lv):
    x = rng.randint(3, 7 if lv < 3 else 9); y = rng.randint(1, x - 1); ans = x - y
    k1, k2 = rng.sample(range(5), 2); c1, c2 = rng.sample(range(6), 2)

    def fig(c, xx, yy, w, h):
        def grp(n, k, col, x0):
            for i in range(n): shape(c, k, x0 + (i % 3) * 22, yy + h - 14 - (i // 3) * 22, 8, COL[col])
        grp(x, k1, c1, xx + 12); c.setFont('Helvetica-Bold', 24); c.setFillColor(colors.black)
        c.drawString(xx + 100, yy + h - 24, '-'); grp(y, k2, c2, xx + 130)
        c.drawString(xx + 220, yy + h - 24, '='); c.setFont('Helvetica-Bold', 30); c.drawString(xx + 250, yy + h - 28, '?')
    opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3), 0))
    return Q('Each picture stands for one object. What will come in place of "?"', [str(o) for o in opts], a,
             f"{x} - {y} = {ans}.", fig=fig, fig_h=78)


ANALOGY = [('Bird', 'Fly', 'Fish', 'Swim', ['Walk', 'Jump', 'Run'],
            "A bird moves by flying, and a fish moves by swimming."), ('Day', 'Sun', 'Night', 'Moon', ['Cloud', 'Rain', 'Tree'],
            "We see the Sun in the day and the Moon at night."),
           ('Hot', 'Cold', 'Up', 'Down', ['High', 'Top', 'Over'],
            "Cold is the opposite of hot, and down is the opposite of up."), ('Cow', 'Milk', 'Hen', 'Egg', ['Meat', 'Grass', 'Nest'],
            "A cow gives us milk, and a hen gives us eggs."),
           ('Puppy', 'Dog', 'Kitten', 'Cat', ['Cow', 'Mouse', 'Lion'],
            "A puppy is a baby dog, and a kitten is a baby cat."), ('Eye', 'See', 'Ear', 'Hear', ['Smell', 'Taste', 'Touch'],
            "You see with your eyes, and you hear with your ears."),
           ('Teacher', 'School', 'Doctor', 'Hospital', ['Shop', 'Farm', 'Home'],
            "A teacher works in a school, and a doctor works in a hospital."), ('Hand', 'Glove', 'Foot', 'Sock', ['Hat', 'Belt', 'Cap'],
            "A glove covers your hand, and a sock covers your foot."),
           ('Bee', 'Honey', 'Cow', 'Milk', ['Wool', 'Silk', 'Oil'],
            "A bee makes honey, and a cow makes milk."), ('Pen', 'Write', 'Knife', 'Cut', ['Eat', 'Draw', 'Read'],
            "A pen is for writing, and a knife is for cutting."),
           ('Fast', 'Slow', 'Big', 'Small', ['Large', 'Tall', 'Huge'],
            "Slow is the opposite of fast, and small is the opposite of big."), ('Sun', 'Hot', 'Ice', 'Cold', ['Warm', 'Wet', 'Dry'],
            "The Sun feels hot, and ice feels cold.")]


def a_analogy(rng, lv):
    if lv >= 2:
        a1, b1, a2, b2, wr, link = rng.choice(ANALOGY_HARD[min(lv, 3)])
        opts, a = mc(rng, b2, wr)
        return Q(f"{a1} is to {b1} as {a2} is to ___", opts, a, f"{link} So the word is '{b2}'.")
    a1, b1, a2, b2, wr, link = rng.choice(ANALOGY)
    opts, a = mc(rng, b2, wr)
    return Q(f"{a1} is to {b1} as {a2} is to ___", opts, a, f"{link} So the word is '{b2}'.")


def a_relation(rng, lv):
    t = rng.choice(['count', 'color', 'shape'])
    k1, k3 = rng.sample(range(5), 2); c1, c3 = rng.sample(range(6), 2)
    n1, n3 = rng.randint(1, 2), rng.randint(1, 3); X = rng.randint(0, 5); Y = rng.randint(0, 4)
    s1, s3 = (k1, c1, n1, 0), (k3, c3, n3, 0)
    if t == 'count': s2, ans, why = (k1, c1, n1 + 1, 0), (k3, c3, n3 + 1, 0), "One more shape is added."
    elif t == 'color': s2, ans, why = (k1, X, n1, 0), (k3, X, n3, 0), f"The shapes become {CNAME[X]}."
    else: s2, ans, why = (Y, c1, n1, 0), (Y, c3, n3, 0), "The shape changes to the same new shape."
    if s2 == s1 or ans == s3 or (t == 'color' and X in (c1, c3)) or (t == 'shape' and Y in (k1, k3)): return a_relation(rng, lv)
    opts, a = mc(rng, ans, seq_variants(rng, ans))

    def fig(c, x, y, w, h):
        s = 58
        for i, sp in enumerate([s1, s2, s3]):
            x0 = x + i * (s + 25) + (30 if i == 2 else 0)
            c.setStrokeColor(colors.lightgrey); c.rect(x0, y + 4, s, s); cell(c, x0, y + 4, s, s, sp)
            if i == 0: c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 18); c.drawString(x0 + s + 4, y + 26, '->')
            if i == 2: c.drawString(x0 + s + 4, y + 26, '->')
        qmark(c, x + 3 * (s + 25) + 30, y + 4, s, s)
    return Q("Image 1 and 2 have a relationship. From the given options choose the image that goes with image 3 in the same way.",
             opts, a, why, fig=fig, fig_h=72, od=lambda c, x, y, w, h, sp: cell(c, x, y, w, h, sp), opt_h=56, opt_w=70)


NAMES = ['Ria', 'Sam', 'Tom', 'Anu', 'Max', 'Zoya', 'Ben', 'Mia']


def a_logic(rng, lv):
    if lv >= 2:  # four children and shuffled clues; level 3 also words some clues the other way round
        p = rng.sample(NAMES, 4)
        more, less, most, least = rng.choice([('taller', 'shorter', 'tallest', 'shortest'), ('older', 'younger', 'oldest', 'youngest'), ('faster', 'slower', 'fastest', 'slowest')])
        cl = [f"{p[i + 1]} is {less} than {p[i]}." if lv >= 3 and rng.random() < .5 else f"{p[i]} is {more} than {p[i + 1]}." for i in range(3)]
        rng.shuffle(cl)
        idx, which = rng.choice([(0, most), (3, least)] + ([(1, f'second {most}')] if lv >= 3 else []))
        opts, i = mc(rng, p[idx], [x for x in p if x != p[idx]])
        return Q(' '.join(cl) + f" Who is the {which}?", opts, i, f"From {most} to {least} the order is {', '.join(p)}.")
    n = rng.sample(NAMES, 4); top = rng.random() < .5; adj = rng.choice([('taller', 'tallest', 'shortest'), ('older', 'oldest', 'youngest'), ('faster', 'fastest', 'slowest')])
    a, b, c_ = n[0], n[1], n[2]
    txt = f"{a} is {adj[0]} than {b}. {b} is {adj[0]} than {c_}. Who is the {adj[1] if top else adj[2]}?"
    ans = a if top else c_
    opts, i = mc(rng, ans, [x for x in n if x != ans])
    return Q(txt, opts, i, f"{a} is {adj[0]} than {b}, and {b} is {adj[0]} than {c_}. So the order from {adj[1]} to {adj[2]} is {a}, {b}, {c_}.")


# ---------- VISUAL ----------
def v_count(rng, lv):
    kinds = rng.sample(range(3), 3); tgt = kinds[0]
    cnt = {k: rng.randint(2, 4 + 2 * lv) for k in kinds}
    cnt[tgt] = rng.randint(3, 4 + 3 * lv)
    pts = []; Wd, Hd = 330, 150
    rs = 11
    for k, n in cnt.items():
        for _ in range(n):
            for _ in range(400):
                p = (rng.randint(rs + 6, Wd - rs - 6), rng.randint(rs + 6, Hd - rs - 6))
                if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > (rs * 2.4) ** 2 for q in pts + []): break
            else: return v_count(rng, lv)
            pts.append(p)
    order = [k for k, n in cnt.items() for _ in range(n)]
    cols = {k: i for i, k in enumerate(kinds)}; ccol = [rng.randrange(6) for _ in order]

    def fig(c, x, y, w, h):
        frame(c, x, y + 4, Wd, Hd)
        for p, k, cc in zip(pts, order, ccol):
            shape(c, k, x + p[0], y + 4 + p[1], rs, COL[cc] if lv >= 3 else COL[cols[k] * 2 % 6])
    nm = {0: 'circles', 1: 'squares', 2: 'triangles'}[tgt]
    ans = cnt[tgt]; opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3, 4), 1))
    return Q(f"Count the number of {nm} in the figure.", [str(o) for o in opts], a, f"There are {ans} {nm}.", fig=fig, fig_h=Hd + 10)


def rot90(g): return tuple(zip(*g[::-1]))
def flipH(g): return tuple(r[::-1] for r in g)
def flipV(g): return g[::-1]


def rand_grid(rng, n, k):
    return tuple(tuple(rng.randint(0, k) for _ in range(n)) for _ in range(n))


def v_same(rng, lv):
    n = 3 if lv < 3 else 4; k = 2 if lv == 1 else 3
    while True:
        g = rand_grid(rng, n, k)
        if len({g, flipH(g), flipV(g), rot90(g)}) == 4: break
    def tweak():
        r, cc = rng.randrange(n), rng.randrange(n); row = list(g[r]); row[cc] = (row[cc] + rng.randint(1, k)) % (k + 1)
        return g[:r] + (tuple(row),) + g[r + 1:]
    wr = [tweak() for _ in range(8)]
    if lv >= 2: wr = [flipH(g), rot90(g)] + wr
    wr = [w for w in wr if w != g]
    opts, a = mc(rng, g, wr)
    return Q("Find the image which is exactly the same as the given image X.", opts, a,
             "Check each box row by row; only one matches X exactly.",
             fig=lambda c, x, y, w, h: (grid(c, x, y + 4, 80, h - 8, g), c.setFont('Helvetica-Bold', 14), c.setFillColor(colors.black), c.drawString(x + 90, y + h / 2 - 4, 'X')),
             fig_h=90, od=lambda c, x, y, w, h, gg: grid(c, x, y, w, h, gg), opt_h=64, opt_w=64)


def v_transform(rng, lv, mode):
    n = 3
    while True:
        g = rand_grid(rng, n, 3)
        corr = flipH(g) if mode == 'mirror' else rot90(g)
        wr = [flipV(g), rot90(g) if mode == 'mirror' else flipH(g), rot90(rot90(rot90(g))), g, rot90(rot90(g))]
        if len({g, corr, *wr[:3]}) == 5 and len(set(wr)) >= 4: break
    wr = [w for w in wr if w != corr]
    opts, a = mc(rng, corr, wr)
    t = ("Flip the picture left to right (like a mirror on its side). Which option shows it?" if mode == 'mirror'
         else "Turn the picture a quarter-turn clockwise (to the right). Which option shows it?")
    return Q(t, opts, a, "Left-right flip: every row is reversed." if mode == 'mirror' else "Turn clockwise: the left column becomes the top row.",
             fig=lambda c, x, y, w, h: grid(c, x, y + 4, 80, h - 8, g), fig_h=90,
             od=lambda c, x, y, w, h, gg: grid(c, x, y, w, h, gg), opt_h=64, opt_w=64)


def v_mirror(rng, lv): return v_transform(rng, lv, 'mirror')
def v_rotate(rng, lv): return v_transform(rng, lv, 'rotate')


def v_odd_img(rng, lv):
    k, col = rng.randrange(5), rng.randrange(6)
    common = (k, col, 1, 0); attr = rng.choice(['kind', 'color'] if lv < 3 else ['kind', 'color', 'count'])
    odd = {'kind': ((k + rng.randint(1, 4)) % 5, col, 1, 0), 'color': (k, (col + rng.randint(1, 5)) % 6, 1, 0),
           'count': (k, col, 2, 0)}[attr]
    pos = rng.randrange(4); items = [common] * 4; items[pos] = odd
    return Q("Find the image which is different from the others.", items, pos, f"Three images match; one has a different {attr}.",
             od=lambda c, x, y, w, h, sp: cell(c, x, y, w, h, sp), opt_h=56, opt_w=70)


def v_missing(rng, lv):
    kinds = rng.sample(range(5), 3); cols = rng.sample(range(6), 3)
    spec = lambda r, c_: (kinds[(r + c_) % 3], cols[(r - c_) % 3], 1, 0)
    hr, hc = rng.randrange(3), rng.randrange(3); ans = spec(hr, hc)
    wr = [spec(r, c_) for r in range(3) for c_ in range(3) if spec(r, c_) != ans]; rng.shuffle(wr)
    opts, a = mc(rng, ans, wr)

    def fig(c, x, y, w, h):
        s = 54
        for r in range(3):
            for k in range(3):
                bx, by = x + k * s, y + 4 + (2 - r) * s
                if (r, k) == (hr, hc): qmark(c, bx, by, s, s)
                else: c.setStrokeColor(colors.lightgrey); c.rect(bx, by, s, s); cell(c, bx, by, s, s, spec(r, k))
    return Q("Which of the pictures will complete the pattern in the grid?", opts, a,
             "Each row and each column has every shape once, and every colour once.", fig=fig, fig_h=170,
             od=lambda c, x, y, w, h, sp: cell(c, x, y, w, h, sp), opt_h=56, opt_w=70)


def v_sides(rng, lv):
    n = rng.randint(3, 8); word = rng.choice(['sides', 'corners'])
    opts, a = mc(rng, str(n), [str(x) for x in nums_near(rng, n, (1, 2, 3), 3)])
    return Q(f"How many {word} does this shape have?", opts, a, f"Put a finger on one of the {word} and count all the way round: {n}.",
             fig=lambda c, x, y, w, h: poly(c, n, x + 60, y + h / 2, 42, COL[n % 6]), fig_h=100)


def v_tower(rng, lv):
    hs = rng.sample(range(2, 10), 4); mode = rng.choice(['tallest', 'shortest', 'diff'])

    def fig(c, x, y, w, h):
        for i, hh in enumerate(hs):
            for b in range(hh):
                c.setFillColor(COL[i]); c.setStrokeColor(colors.black); c.rect(x + 20 + i * 60, y + 18 + b * 11, 34, 11, 1, 1)
            c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 12); c.drawCentredString(x + 37 + i * 60, y + 4, 'ABCD'[i])
    if mode == 'diff':
        ans = max(hs) - min(hs); opts, a = mc(rng, str(ans), [str(x) for x in nums_near(rng, ans, (1, 2, 3, 4), 1)])
        t, why = "How many more blocks does the tallest tower have than the shortest?", f"Count the blocks: the tallest has {max(hs)} and the shortest has {min(hs)}. {max(hs)} - {min(hs)} = {ans}."
    else:
        i = hs.index(max(hs) if mode == 'tallest' else min(hs)); t = f"Which tower is the {mode}?"
        opts, a = mc(rng, 'ABCD'[i], [x for x in 'ABCD' if x != 'ABCD'[i]]); why = f"Tower {'ABCD'[i]} has {hs[i]} blocks, {'more' if mode == 'tallest' else 'fewer'} than any other tower."
    return Q(t, opts, a, why, fig=fig, fig_h=130)


SKILLS = {
    'Numerical Ability': [n_same, n_series, n_odd, n_abacus, n_missing, n_equiv, n_dice, n_objects, n_tens_ones, n_blank],
    'Analytical Thinking': [a_seq, a_seq, a_odd_words, a_series, a_symbol, a_analogy, a_relation, a_logic, n_odd, a_seq],
    'Visual': [v_count, v_count, v_same, v_same, v_odd_img, v_mirror, v_rotate, v_missing, v_sides, v_tower],
}


def pools():
    """Skill -> list of question functions. Picture types (types2) are weighted in twice."""
    import types2 as t
    N = [n_same, n_series, n_odd, n_abacus, n_missing, n_equiv, n_dice, n_blank, n_greatest, t.n_clock, t.n_money, t.n_more, t.n_blocks, t.n_story, t.n_order, t.n_story, t.n_blocks]
    A_ = [t.a_pic_seq, t.a_pic_seq, t.a_picture_sum, t.a_picture_sum, t.a_balance, t.a_analogy_pic, t.a_venn, t.a_arrange, a_series, a_odd_words, a_analogy, a_logic, t.v_odd_pic, t.v_odd_pic, n_odd, t.v_tile]
    V = [t.v_hidden, t.v_dots, t.v_cut, t.v_fold, t.v_count_pics, t.v_count_pics, t.v_mirror_pic, t.v_shadow, t.v_path, t.v_odd_pic, t.v_tile, v_same, v_mirror, v_rotate, v_sides, v_tower, v_count]
    return {'Numerical Ability': N, 'Analytical Thinking': A_, 'Visual': V}


def _d(a, b):
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)): return sum(_d(x, y) for x, y in zip(a, b)) + abs(len(a) - len(b))
    try: return abs(float(a) - float(b))
    except (TypeError, ValueError): return 1 - difflib.SequenceMatcher(None, str(a), str(b)).ratio()


def centrality(q):
    """0 = the right answer is the one most like the other options (the classic giveaway), 3 = the most unlike."""
    sc = [sum(_d(q.opts[i], q.opts[j]) for j in range(4) if j != i) for i in range(4)]
    return sum(s < sc[q.ans] for s in sc)


ODD_ONE = {'w_odd', 'n_odd', 'v_odd_img', 'v_odd_pic', 'a_odd_words', 'n_greatest'}  # the answer is the outlier by definition
NOT_TYPED = {'Greatest', 'Odd', 'Equiv', 'Missing', 'Same'}  # the options are the question, so they cannot be typed in


EQ = 'Feelings & Friends'


def _zero(skill, rng):
    """Ten makers for a 4-5 year old: a question is at most about 10 words and the work is in the pictures.
    shortcut: Verbal and Feelings still need a grown-up to read the words (the Read to me button helps), and their small banks repeat across sheets."""
    import types2 as t, types4, types5 as t5
    Z = {'Numerical Ability': [n_objects, n_objects, n_dice, t.n_more, n_odd],
         'Analytical Thinking': [t.a_pic_seq, t.a_pic_seq, t.v_odd_pic, a_seq],
         'Visual': [v_count, t.v_count_pics, t.v_odd_pic, t.v_shadow, t.v_hidden],
         'Memory & Concentration': [t5.m_gone, t5.m_place, t5.m_after, t5.m_number, t5.m_colours],
         'Verbal': [t5.w_rhyme, t5.w_odd, t5.w_abc],
         EQ: [types4.e_feeling, types4.e_response]}
    pool = list(dict.fromkeys(f for k, v in Z.items() if k != EQ for f in v)) if skill == 'Mixed' else Z[skill]
    return rng.sample(pool, 10) if len(pool) >= 10 else rng.choices(pool, k=10)


def plan(skill, num, lv):
    """The ten question makers of a sheet, in order, the random source they share, and the level they build at."""
    import types3, types5
    eq = skill == EQ
    own = skill in types5.POOLS  # Verbal and Memory & Concentration carry their own five levels
    if eq: lv = min(lv, 3)  # Feelings & Friends has three levels
    rng = random.Random(f"{skill}-{num}-{lv}-v3")
    pl_ = pools()
    if lv == 0: fs = _zero(skill, rng)  # Level 0, ages 4-5: only short, picture-first makers (see make(): they build at level 1 settings)
    elif eq: import types4; fs = list(types4.POOL); rng.shuffle(fs)
    elif own: fs = rng.sample(types5.POOLS[skill], 10)
    else:
        pool = list(dict.fromkeys(f for v in pl_.values() for f in v)) if skill == 'Mixed' else list(dict.fromkeys(pl_[skill]))
        fs = rng.sample(pool, 10)
    if lv >= 4 and not own:  # Challenge / Genius: every question is a multi-step type from types3 (repeats allowed when the pool is short)
        hp = list(dict.fromkeys(f for v in types3.HARD.values() for f in v)) if skill == 'Mixed' else list(dict.fromkeys(types3.HARD[skill]))
        fs = rng.sample(hp, 10) if len(hp) >= 10 else rng.sample(hp, len(hp)) + rng.choices(hp, k=10 - len(hp))
        rng.shuffle(fs)
    return fs, rng, lv


def make(f, rng, lv):
    """One question from maker f, labelled with its kind."""
    import types2 as t, types3, types4, types5
    lv = max(lv, 1)  # level 0 builds with the level 1 settings
    q, target = None, rng.randrange(4)  # the right answer's "centrality" is drawn at random so the options never give it away
    for _ in range(16):
        try: cand = f(rng, lv if f.__module__ in ('types3', 'types5') else min(lv, 3))
        except (ValueError, AssertionError, IndexError, KeyError, RecursionError): continue
        q = q or cand
        if f.__name__ in ODD_ONE or centrality(cand) == target: q = cand; break
    if q is None: f = n_blank; q = f(rng, min(lv, 3))
    q.kind = t.LABEL.get(f.__name__) or types3.LABEL.get(f.__name__) or types4.LABEL.get(f.__name__) or types5.LABEL.get(f.__name__) or f.__name__.split('_', 1)[1].replace('_', ' ').title()
    q.typein = lv >= 3 and q.kind not in NOT_TYPED and all(re.fullmatch(r'-?\d+', str(o)) for o in q.opts)
    assert 0 <= q.ans < 4 and len(q.opts) == 4
    return q


sheet_build_lock = threading.RLock()
V1_KEPT = 2  # Verbal level 1 sheets 1-2 were already answered by the children, so they stay exactly as they were
_v1 = {}


def _key(q): return (q.text, tuple(str(o) for o in q.opts))


def _verbal1(num):
    """Verbal level 1 draws from small word banks, so 600 slots repeated about 100 questions. From sheet 3 on, a question already
    used on an earlier sheet is redrawn with a new seed (up to 8 tries; a bank that runs out keeps its repeat)."""
    with sheet_build_lock:
        for n in range(len(_v1) + 1, num + 1):
            fs, rng, lv = plan('Verbal', n, 1); qs = [make(f, rng, lv) for f in fs]
            if n > V1_KEPT:
                seen = {_key(q) for m in range(1, n) for q in _v1[m]}
                for i, f in enumerate(fs):
                    for j in range(8):
                        if _key(qs[i]) not in seen: break
                        qs[i] = make(f, random.Random(f"Verbal-{n}-1-{i}-uniq{j}"), lv)
            _v1[n] = qs
        return _v1[num]


def build(skill, num, lv):
    if skill == 'Verbal' and lv == 1 and V1_KEPT < num <= 60: return list(_verbal1(num))
    fs, rng, lv = plan(skill, num, lv)
    qs = [make(f, rng, lv) for f in fs]
    if lv == 0:  # a small pool may draw the same question twice on one sheet: redraw
        for i, f in enumerate(fs):
            for j in range(8):
                if _key(qs[i]) not in {_key(x) for x in qs[:i]}: break
                qs[i] = make(f, random.Random(f"{skill}-{num}-0-{i}-uniq{j}"), lv)
    return qs


def variant(skill, num, lv, qi, v):
    """A new question of the same kind as slot qi, with new numbers. v = 1, 2, ... for each Fix-it try; the same v always gives the same question."""
    fs, _, lv = plan(skill, num, lv); old = build(skill, num, lv)[qi]
    for j in range(8):  # a maker with a tiny pool may draw the original again; try other seeds
        q = make(fs[qi], random.Random(f"{skill}-{num}-{lv}-{qi}-fix{v}-{j}"), lv)
        if (q.text, [str(o) for o in q.opts]) != (old.text, [str(o) for o in old.opts]): break
    return q


# ---------- PDF ----------
def header(c, skill, num, page, key=False):
    c.setFillColor(colors.HexColor('#1e88e5')); c.rect(0, H - 34, W, 34, 0, 1)
    c.setFillColor(colors.white); c.setFont('Helvetica-Bold', 16); c.drawString(M, H - 24, 'ThinkSheet')
    c.setFont('Helvetica', 9); c.drawRightString(W - M, H - 22, 'Name: ____________________   Date: ____________   Time: ______   Score: ____ / 10')
    c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 13)
    c.drawCentredString(W / 2, H - 58, f"Skill: {skill} :: Worksheet Number : {num}" + ("  (ANSWER KEY)" if key else ''))
    c.setStrokeColor(colors.HexColor('#80deea')); c.line(M, H - 66, W - M, H - 66)
    c.setFillColor(colors.grey); c.setFont('Helvetica', 8); c.drawCentredString(W / 2, 22, f"Page {page}")
    return H - 86


def q_height(q, tw):
    lines = sum(len(simpleSplit(l, 'Helvetica-Bold', 11, tw)) for l in f"Q? - {q.text}".split('\n'))
    h = 15 * lines + 8 + q.fig_h + (6 if q.fig_h else 0)
    h += 2 * (q.opt_h + 14) + 6 if q.od else 2 * 22 + 6
    return h + 14


def make_pdf(path, skill, num, qs, key=False):
    c = canvas.Canvas(path, pagesize=A4); c.setTitle(f"{skill} worksheet {num}")
    page = 1; y = header(c, skill, num, page, key); tw = W - 2 * M
    for i, q in enumerate(qs, 1):
        if key:
            lines = simpleSplit(f"Q{i}.  {LET[q.ans]})  {q.why}", 'Helvetica', 11, tw)
            if y - 15 * len(lines) < 50: c.showPage(); page += 1; y = header(c, skill, num, page, key)
            c.setFont('Helvetica', 11); c.setFillColor(colors.black)
            for l in lines: c.drawString(M, y, l); y -= 15
            y -= 6; continue
        need = q_height(q, tw)
        if y - need < 45: c.showPage(); page += 1; y = header(c, skill, num, page)
        c.setFont('Helvetica-Bold', 11); c.setFillColor(colors.black)
        for l in f"Q{i} - {q.text}".split('\n'):
            for ll in simpleSplit(l, 'Helvetica-Bold', 11, tw): c.drawString(M, y - 11, ll); y -= 15
        y -= 6
        if q.fig: q.fig(c, M, y - q.fig_h, tw, q.fig_h); y -= q.fig_h + 6
        colx = [M + 8, M + tw / 2 + 8]
        for j, o in enumerate(q.opts):
            x, row = colx[j % 2], j // 2
            if q.od:
                by = y - (row + 1) * (q.opt_h + 14) + 6
                c.setFont('Helvetica', 11); c.setFillColor(colors.black); c.drawString(x, by + q.opt_h / 2 - 3, f"{LET[j]})")
                c.setStrokeColor(colors.HexColor('#bdbdbd')); c.rect(x + 18, by, q.opt_w, q.opt_h)
                q.od(c, x + 20, by + 2, q.opt_w - 4, q.opt_h - 4, o)
            else:
                c.setFont('Helvetica', 11); c.setFillColor(colors.black); c.drawString(x, y - (row + 1) * 22 + 6, f"{LET[j]}) {o}")
        y -= (2 * (q.opt_h + 14) if q.od else 2 * 22) + 20
    c.save()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--skill', default='all', help="numerical|analytical|visual|mixed|all")
    ap.add_argument('--start', type=int, default=1); ap.add_argument('--count', type=int, default=1)
    ap.add_argument('--level', type=int, default=2, choices=[1, 2, 3, 4, 5]); ap.add_argument('--out', default='out')
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    if a.selftest:
        for lv in (1, 2, 3):
            for n in range(1, 120):
                for sk in list(SKILLS) + ['Mixed']: build(sk, n, lv)
        print('selftest ok: 3 levels x 119 sheets x 4 skill sets'); return
    pick = {'numerical': ['Numerical Ability'], 'analytical': ['Analytical Thinking'], 'visual': ['Visual'], 'mixed': ['Mixed'],
            'all': list(SKILLS)}[a.skill.lower()]
    os.makedirs(a.out, exist_ok=True)
    for sk in pick:
        for n in range(a.start, a.start + a.count):
            qs = build(sk, n, a.level); base = os.path.join(a.out, f"{sk.replace(' ', '')}_L{a.level}_{n:03d}")
            make_pdf(base + '.pdf', sk, n, qs); make_pdf(base + '_answers.pdf', sk, n, qs, key=True)
            print('wrote', base + '.pdf')


if __name__ == '__main__':
    main()
