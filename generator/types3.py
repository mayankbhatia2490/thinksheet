"""Hard types for levels 4 (Challenge) and 5 (Genius): multi-step reasoning, no single-glance answers."""
import itertools
from reportlab.lib import colors
from make_sheets import Q, mc, nums_near, pick3, COL, NAMES, grid, cell, qmark, frame, rot90, flipH, flipV, rand_grid

LABEL = {}


def hard(label):
    def deco(f): LABEL[f.__name__] = label; return f
    return deco


def num_q(rng, text, ans, why, wrongs=(1, 2, 3, 4, 10), lo=1, **kw):
    opts, a = mc(rng, str(ans), [str(x) for x in nums_near(rng, ans, wrongs, lo)])
    return Q(text, opts, a, why, **kw)


def mutate(rng, sp, n, kinds, cols):
    """Change n of (shape, colour, count) of a cell spec to something else that is still in play."""
    sp = list(sp)
    for i in rng.sample(range(3), n):
        if i == 0: sp[0] = rng.choice([k for k in kinds if k != sp[0]])
        elif i == 1: sp[1] = rng.choice([k for k in cols if k != sp[1]])
        else: sp[2] = rng.choice([k for k in (1, 2, 3, 4) if k != sp[2]])
    return tuple(sp)


# ---------------- NUMERICAL ----------------
def traps(rng, ans, bad, text, why, **kw):
    """Wrong options are the answers you get by forgetting a step or using the wrong sum; padded with near numbers if too few."""
    pool = [x for x in dict.fromkeys(bad + nums_near(rng, ans, (1, 2, 3, 5, 10), 1)) if x != ans and x > 0]
    opts, a = mc(rng, str(ans), [str(x) for x in pick3(rng, ans, pool)])
    return Q(text, opts, a, why, **kw)


@hard('Two-step story')
def n3_twostep(rng, lv):
    a, b = rng.sample(NAMES, 2); hi = 20 if lv == 4 else 40
    packs, per = rng.randint(3, 6), rng.randint(6, hi // 2 + 4); total = packs * per
    gave, got = rng.randint(3, total - 5), rng.randint(6, 30)
    if rng.random() < .5:
        ans = total - gave + got
        return traps(rng, ans, [total, total - gave, total + got, total - gave - got, total + gave, packs + per - gave + got],
                     f"{a} has {packs} boxes with {per} stickers in each box. {a} gives {gave} stickers to {b} and then buys {got} more. How many stickers does {a} have now?",
                     f"{packs} x {per} = {total}; {total} - {gave} = {total - gave}; {total - gave} + {got} = {ans}.")
    k = rng.choice([2, 3]); ans = k * per + got
    return traps(rng, ans, [k * per, per + got, total + got, k * per - got, packs * k + got],
                 f"{a} has {total} marbles and shares them equally into {packs} bags. {b} takes {k} bags and gets {got} more marbles. How many marbles does {b} have now?",
                 f"{total} / {packs} = {per} in a bag. {k} x {per} = {k * per}; {k * per} + {got} = {ans}.")


@hard('Find the star')
def n3_unknown(rng, lv):
    s_, k = rng.randint(3, 12), rng.randint(2, 3); c = rng.randint(2, 15)
    total = k * s_ + c; mult = rng.randint(2, 4); sym = rng.choice(['★', '■', '▲'])
    ans = s_ * mult
    return traps(rng, ans, [s_, total * mult, (total - c) * mult, total - c, s_ + mult],
                 f"{' + '.join([sym] * k)} + {c} = {total}.   What is {sym} x {mult}?",
                 f"{k} x {sym} = {total} - {c} = {k * s_}, so {sym} = {s_}. Then {s_} x {mult} = {ans}.")


@hard('Tricky pattern')
def n3_series2(rng, lv):
    if lv >= 5:
        kind, a = rng.choice(['double', 'square', 'minus']), rng.randint(1, 30)
        if kind == 'double':
            d = rng.randint(2, 3); seq = [a + d * (2 ** i - 1) for i in range(6)]; why = f"The jumps double each time: +{d}, +{2 * d}, +{4 * d} ..."
        elif kind == 'square':
            seq = [a + sum(j * j for j in range(1, i + 1)) for i in range(6)]; why = "The jumps are 1x1, 2x2, 3x3, 4x4, then 5x5."
        else:
            d = rng.randint(2, 5); seq = [d + rng.randint(1, 9)]
            for _ in range(5): seq.append(seq[-1] * 2 - d)
            why = f"Each number is double the one before, take away {d}."
        return num_q(rng, f"Find the next number:  {', '.join(map(str, seq[:5]))}, ?", seq[5], why, (2, 4, 1, 3, 5, 8))
    kind = rng.choice(['alt', 'grow', 'two'])
    if kind == 'alt':
        a, d, m = rng.randint(2, 6), rng.randint(2, 6), 2; seq = [a]
        for i in range(6): seq.append(seq[-1] + d if i % 2 == 0 else seq[-1] * m)
        why = f"The pattern is +{d}, x2, +{d}, x2 ..."
    elif kind == 'grow':
        a, d = rng.randint(1, 9), rng.randint(1, 3); seq = [a]
        for i in range(6): seq.append(seq[-1] + d + i)
        why = f"The jumps grow: +{d}, +{d + 1}, +{d + 2} ... each jump is 1 bigger."
    else:
        x, y = rng.randint(2, 9), rng.randint(40, 70); seq = []
        for i in range(3): seq += [x + 3 * i, y - 4 * i]
        seq.append(x + 9); why = f"Two patterns are mixed. Odd places go +3 ({x}, {x + 3}, ...). Even places go -4 ({y}, {y - 4}, ...)."
        ans = y - 12; shown = seq[:6]
        return num_q(rng, f"Find the missing number:  {', '.join(map(str, shown))}, {seq[6]}, ?", ans, why, (2, 4, 3, 1, 5))
    shown, ans = seq[:6], seq[6]
    return num_q(rng, f"Find the next number:  {', '.join(map(str, shown))}, ?", ans, why, (2, 3, 4, 1, 5, 6))


@hard('Magic square')
def n3_magic(rng, lv):
    base = [[2, 7, 6], [9, 5, 1], [4, 3, 8]]; k = rng.randint(0, 6) if lv == 4 else rng.randint(2, 12)
    g = [[v + k for v in r] for r in base]
    if rng.random() < .5: g = [r[::-1] for r in g]
    tot = 15 + 3 * k; hr, hc = rng.randrange(3), rng.randrange(3); ans = g[hr][hc]

    def fig(c, x, y, w, h):
        s = 38
        for r in range(3):
            for k_ in range(3):
                bx, by = x + 20 + k_ * s, y + 6 + (2 - r) * s
                c.setStrokeColor(colors.black); c.setFillColor(colors.HexColor('#e3f2fd')); c.rect(bx, by, s, s, 1, 1)
                c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 16)
                c.drawCentredString(bx + s / 2, by + 12, '?' if (r, k_) == (hr, hc) else str(g[r][k_]))
    return num_q(rng, f"In this magic square every row and column adds up to {tot}. What number replaces the ?", ans,
                 f"Use the row or column with ?: {tot} minus the other two numbers = {ans}.", (1, 2, 3, 4, 5), fig=fig, fig_h=122)


@hard('Age puzzle')
def n3_age(rng, lv):
    a, b = rng.sample(NAMES, 2); y = rng.randint(4, 12 if lv == 4 else 20); d = rng.randint(2, 6); yrs = rng.randint(2, 5)
    s_ = (y + d + y) + 2 * yrs
    return traps(rng, y, [y + d, y + yrs, s_ // 2, (s_ - d) // 2, s_ - d - 2 * yrs, y - yrs, y - d, y + 1, y - 1],
                 f"{a} is {d} years older than {b}. In {yrs} years, their ages will add up to {s_}. How old is {b} now?",
                 f"Now their ages add up to {s_} - {2 * yrs} = {s_ - 2 * yrs}. Take away the {d} extra years: {s_ - 2 * yrs - d}, share between two: {y}.")


@hard('Mystery number')
def n3_digits(rng, lv):
    while True:
        t, o = rng.randint(2, 9), rng.randint(0, 8)
        if t > o and (t + o) % 2 == (t - o) % 2 and t - o >= 2: break
    n = 10 * t + o
    pool = [10 * o + t] if o else []
    pool += [10 * x + y for x in range(1, 10) for y in range(10) if (x + y == t + o or x - y == t - o) and 10 * x + y != n]
    pool = list(dict.fromkeys(pool)); rng.shuffle(pool)
    opts, a = mc(rng, str(n), [str(x) for x in pool])
    return Q(f"I am a 2-digit number. My digits add up to {t + o}. My tens digit is {t - o} more than my ones digit. What number am I?", opts, a,
             f"Tens + ones = {t + o} and tens - ones = {t - o}. So tens = {t}, ones = {o}: {n}.")


@hard('Time travel')
def n3_time(rng, lv):
    h, m = rng.randint(1, 11), rng.choice([5, 10, 15, 20, 25, 30, 35, 40, 45, 50]); dh, dm = rng.randint(1, 3), rng.choice([15, 20, 25, 35, 40, 45, 50])
    tot = h * 60 + m + dh * 60 + dm
    f = lambda H, M: f"{(H - 1) % 12 + 1}:{M % 60:02d}"
    ans = f(*divmod(tot, 60))
    wr = [f(*divmod(t_, 60)) for t_ in pick3(rng, tot, [tot + d for d in (-60, 60, -10, 10, -15, 15, -5, 5, -30, 30, -45, 45, -120, 120)])]
    wr = [w for w in dict.fromkeys(wr) if w != ans]
    opts, a = mc(rng, ans, wr)
    return Q(f"A film starts at {f(h, m)} and lasts {dh} hour{'s' if dh > 1 else ''} {dm} minutes. At what time does it end?", opts, a,
             f"{f(h, m)} + {dh} h = {f(h + dh, m)}; then + {dm} min = {ans}.")


# ---------------- ANALYTICAL ----------------
@hard('Line-up clues')
def a3_order(rng, lv):
    n = 6 if lv >= 5 else 5; p = rng.sample(NAMES, n); adj = rng.choice([('taller', 'tallest', 'shortest'), ('older', 'oldest', 'youngest'), ('faster', 'fastest', 'slowest')])
    cl = [f"{p[i]} is {adj[0]} than {p[i + 1]}." for i in range(n - 1)]; rng.shuffle(cl)
    if lv >= 5:  # six children, some clues worded the other way round, and a harder place to find
        less = {'taller': 'shorter', 'older': 'younger', 'faster': 'slower'}[adj[0]]
        cl = [f"{p[i + 1]} is {less} than {p[i]}." if rng.random() < .5 else f"{p[i]} is {adj[0]} than {p[i + 1]}." for i in range(n - 1)]; rng.shuffle(cl)
        idx, q = rng.choice([(2, f'the third {adj[1]}'), (3, f'the third {adj[2]}'), (4, f'the second {adj[2]}')])
    else:
        what = rng.choice(['mid', 'second', 'fourth'])
        idx = {'mid': 2, 'second': 1, 'fourth': 3}[what]; q = {'mid': 'in the middle', 'second': f'the second {adj[1]}', 'fourth': f'the second {adj[2]}'}[what]
    wr = [x for x in p if x != p[idx]]
    opts, a = mc(rng, p[idx], wr)
    return Q(f"Read the clues.  {'  '.join(cl)}\nWho is {q}?", opts, a, f"Put them in order from {adj[1]} to {adj[2]}: {', '.join(p)}. So the answer is {p[idx]}.")


@hard('Who is lying?')
def a3_truth(rng, lv):
    for _ in range(200):
        box = ['red', 'blue', 'green'] + (['yellow'] if lv >= 5 else []); sts = []
        for b in box:
            tgt = rng.choice(box); neg = rng.random() < .5; sts.append((tgt, neg))
        holds = [[(pos == box.index(t)) != ng for t, ng in sts] for pos in range(len(box))]
        ok = [pos for pos in range(len(box)) if sum(holds[pos]) == 1]
        if len(ok) == 1: break
    else: raise ValueError
    ans = box[ok[0]]
    notes = '  '.join(f"The {b} box says: \"The prize is {'not ' if ng else ''}in the {t} box.\"" for b, (t, ng) in zip(box, sts))
    opts, a = mc(rng, ans, [x for x in (box if lv >= 5 else box + ['cannot tell']) if x != ans])
    return Q(f"A prize is in one of {'four' if lv >= 5 else 'three'} boxes.  {notes}\nOnly ONE of the {'four' if lv >= 5 else 'three'} notes is true. Which box has the prize?", opts, a,
             f"Try each box. Only when the prize is in the {ans} box is exactly one note true.")


def shift(word, k): return ''.join(chr((ord(ch) - 65 + k) % 26 + 65) for ch in word)


@hard('Secret code')
def a3_code(rng, lv):
    words = ['CAT', 'DOG', 'SUN', 'PEN', 'BAG', 'HAT', 'MAP', 'CUP', 'FOX', 'ANT', 'BED', 'KEY']
    w1, w2 = rng.sample(words, 2); k = rng.choice([1, 2, 3, -1, -2]) if lv == 4 else rng.choice([2, 3, 4, -2, -3])
    ans = shift(w2, k)
    wr = [shift(w2, kk) for kk in (1, 2, 3, -1, -2, 4, -3, -4) if kk != k] + [w2[::-1]]
    opts, a = mc(rng, ans, list(dict.fromkeys(wr)))
    return Q(f"In a secret code, {w1} is written as {shift(w1, k)}. How is {w2} written in the same code?", opts, a,
             f"Every letter moves {abs(k)} step{'s' if abs(k) > 1 else ''} {'forward' if k > 0 else 'back'} in the alphabet. {w2} becomes {ans}.")


@hard('Letter pattern')
def a3_letters(rng, lv):
    if lv >= 5:  # two patterns at once: the first letter jumps further each time, the second goes backwards
        f0, k = rng.randint(0, 5), rng.randint(2, 3); s0 = rng.randint(4 * k + 1, 24)
        L = lambda i: chr(65 + i); pr = [(f0 + j, s0 - k * i) for i, j in enumerate((0, 1, 3, 6, 10))]
        f, s = pr[4]; f2 = f + rng.choice([-1, 1])
        opts, a = mc(rng, L(f) + L(s), [L(f) + L(s + 1), L(f2) + L(s), L(f2) + L(s + 1)])
        return Q(f"Which pair of letters comes next?   {', '.join(L(x) + L(y) for x, y in pr[:4])}, ?", opts, a,
                 f"The first letter jumps 1, 2, 3 and then 4. The second goes back {k} each time. So the pair is {L(f)}{L(s)}.")
    gap = rng.randint(1, 2); st = rng.randint(0, 5); seq = [st]
    for i in range(5): seq.append(seq[-1] + gap + i)
    if seq[-1] > 25: raise ValueError
    L = lambda i: chr(65 + i); ans = L(seq[5])
    wr = [L(seq[5] + d) for d in (1, -1, 2, -2, 3) if 0 <= seq[5] + d <= 25]
    opts, a = mc(rng, ans, wr)
    return Q(f"Which letter comes next?   {', '.join(L(i) for i in seq[:5])}, ?", opts, a,
             f"Count the jumps: +{gap}, +{gap + 1}, +{gap + 2}, +{gap + 3}, and next +{gap + 4}. {L(seq[4])} + {gap + 4} = {ans}.")


# Level 5: two rules to join, or a sentence that tempts a wrong jump.
IFTHEN_HARD = [
    ("Every dancer in the club can sing. Some singers in the club play drums. Mia is a dancer in the club.", "Mia can sing.",
     ["Mia plays drums.", "Every singer in the club is a dancer.", "Some dancers in the club cannot sing."], "All dancers can sing and Mia is a dancer. Nothing says Mia is one of the drummers."),
    ("If the shop is open, the light is on. If the light is on, the sign is lit. The sign is NOT lit.", "The shop is not open.",
     ["The shop is open.", "The light is on.", "The sign is broken."], "No lit sign means the light is off, and no light means the shop is not open."),
    ("Nobody who is late gets a sticker. Everyone in the red group got a sticker.", "Nobody in the red group was late.",
     ["Everyone who was on time got a sticker.", "The red group arrived first.", "Some of the red group were late."], "A late child gets no sticker. All the red group got one, so none of them was late."),
    ("Every square in the box is blue. Some blue things in the box are big. There is a red shape in the box.", "The red shape is not a square.",
     ["The red shape is big.", "All big things in the box are blue.", "The red shape is a circle."], "Every square is blue, so a red shape cannot be a square."),
    ("Either Omar or Lena has the key. Omar does not have it. Whoever has the key must open the gate.", "Lena must open the gate.",
     ["Omar must open the gate.", "Lena lost the key.", "Nobody has the key."], "Omar does not have it, so Lena does, and the one with the key opens the gate."),
    ("All the cats in the house like milk. Some animals that like milk can climb. Tiger does not like milk.", "Tiger is not one of the cats in the house.",
     ["Tiger cannot climb.", "Tiger is a dog.", "All animals that can climb like milk."], "Every cat in the house likes milk. Tiger does not, so Tiger is not one of them."),
    ("If Sara practises, she passes. If Sara passes, she gets a bike. Sara did not get a bike.", "Sara did not practise.",
     ["Sara practised but did not pass.", "Sara passed the test.", "Sara does not like bikes."], "No bike means she did not pass, and not passing means she did not practise."),
    ("If the alarm rings, everyone goes outside. When everyone is outside, the class is empty. The class is NOT empty.", "The alarm did not ring.",
     ["The alarm rang.", "Everyone is outside.", "The alarm is broken."], "The class is not empty, so not everyone went outside, so the alarm did not ring."),
    ("No green toy in the box has wheels. All the cars in the box have wheels. Zed is a green toy in the box.", "Zed is not a car.",
     ["Zed is a ball.", "All the toys without wheels are green.", "Zed is a car without wheels."], "Zed is green, so Zed has no wheels, and every car has wheels."),
    ("The gate or the door is open. If the gate is open, the dog is in the garden. The dog is NOT in the garden.", "The door is open.",
     ["The gate is open.", "The gate and the door are both shut.", "The dog is lost."], "The dog is not in the garden, so the gate is not open. That leaves the door."),
]
@hard('Think it through')
def a3_ifthen(rng, lv):
    if lv >= 5:
        txt, ans, wr, why = rng.choice(IFTHEN_HARD); opts, a = mc(rng, ans, wr)
        return Q(txt + "  Which sentence MUST be true?", opts, a, why)
    n = rng.choice(NAMES)
    items = [
        (f"Every pupil in class 3 has a library card. {n} is in class 3.  Which sentence MUST be true?", f"{n} has a library card.",
         [f"{n} is in class 4.", "Every pupil in class 4 has a library card.", f"{n} has no books."], "All class 3 pupils have a card and she/he is one of them."),
        ("If it rains, the match is cancelled. The match was NOT cancelled.  Which sentence MUST be true?", "It did not rain.",
         ["It rained.", "It will rain tomorrow.", "The match was played in the rain."], "If it had rained the match would be cancelled. It wasn't, so it did not rain."),
        (f"All the red balls are in box A. {n} has a ball that is NOT in box A.  Which sentence MUST be true?", f"{n}'s ball is not red.",
         [f"{n}'s ball is red.", "Box A is empty.", "All balls are red."], "A red ball would be in box A. This ball is not in box A, so it is not red."),
        (f"Everyone who wins a prize gets a medal. {n} has no medal.  Which sentence MUST be true?", f"{n} did not win a prize.",
         [f"{n} won a prize.", f"{n} will get a medal tomorrow.", "Nobody won a prize."], "A winner would have a medal. No medal means no prize."),
        ("No bird in the zoo is a mammal. Every bat in the zoo is a mammal.  Which sentence MUST be true?", "No bat in the zoo is a bird.",
         ["Some bats in the zoo are birds.", "Every mammal in the zoo is a bat.", "Birds in the zoo can fly."], "Bats are mammals and no mammal in the zoo is a bird."),
        (f"{n} is older than Ravi. Ravi is older than Priya.  Which sentence MUST be true?", f"Priya is younger than {n}.",
         [f"{n} is the oldest of all children.", f"Priya is {n}'s sister.", "Ravi is the youngest."], f"Older-than chains can be joined: {n} > Ravi > Priya."),
        ("Only members can use the pool. Dev is using the pool.  Which sentence MUST be true?", "Dev is a member.",
         ["Dev is a swimmer.", "All members are using the pool.", "Dev has a towel."], "If only members may use it, anyone using it is a member."),
    ]
    txt, ans, wr, why = rng.choice(items); opts, a = mc(rng, ans, wr)
    return Q(txt, opts, a, why)


@hard('Clue chain')
def a3_chain(rng, lv):
    if lv >= 5:  # one more link in the chain and everything to add up
        a_, b_, c_, d_ = rng.sample(NAMES, 4); r = rng.randint(4, 9); d = rng.randint(3, 9); m = rng.randint(2, 3); k = rng.randint(2, 5)
        tom = r * m; sam = tom + d; low = sam - k; ans = r + tom + sam + low
        txt = f"{c_} has {r} marbles. {b_} has {m} times as many as {c_}. {a_} has {d} more than {b_}. {d_} has {k} fewer than {a_}. How many marbles do all four have altogether?"
        return traps(rng, ans, [ans - r, ans + 2 * k, r + tom + sam, ans + k, ans - low + k], txt, f"{c_}: {r}. {b_}: {tom}. {a_}: {sam}. {d_}: {low}. Together: {ans}.")
    a_, b_, c_ = rng.sample(NAMES, 3); r = rng.randint(4, 9); d = rng.randint(3, 9); m = rng.randint(2, 3)
    tom = r * m; sam = tom + d
    if rng.random() < .5:
        txt = f"{c_} has {r} marbles. {b_} has {m} times as many as {c_}. {a_} has {d} more than {b_}. How many marbles do {a_} and {b_} have together?"
        ans = sam + tom; why = f"{b_}: {r} x {m} = {tom}. {a_}: {tom} + {d} = {sam}. Together: {sam} + {tom} = {ans}."; bad = [sam, tom, sam + r, r + m + d, sam + tom + r, r * m + d + m]
    else:
        txt = f"{c_} has {r} marbles. {b_} has {m} times as many as {c_}. {a_} has {d} more than {b_}. How many more marbles does {a_} have than {c_}?"
        ans = sam - r; why = f"{b_} has {tom}, {a_} has {sam}. {sam} - {r} = {ans}."; bad = [d, tom, sam, tom - r, tom + d - m, sam + r]
    return traps(rng, ans, bad, txt, why)


@hard('Number grid')
def a3_latin(rng, lv):
    n = 4; base = [[(r + c) % n for c in range(n)] for r in range(n)]
    pr, pc, ps = rng.sample(range(n), n), rng.sample(range(n), n), rng.sample(range(1, n + 1), n)
    g = [[ps[base[pr[r]][pc[c]]] for c in range(n)] for r in range(n)]
    hr, hc = rng.randrange(n), rng.randrange(n); ans = g[hr][hc]
    blank = {(hr, hc)}
    others = [(r, c) for r in range(n) for c in range(n) if r != hr and c != hc]
    for r, c in rng.sample(others, 3 if lv == 4 else 5): blank.add((r, c))
    if lv == 5: blank.add((hr, rng.choice([c for c in range(n) if c != hc])))  # the row is no use, the column must be read
    show = [[None if (r, c) in blank else g[r][c] for c in range(n)] for r in range(n)]

    def fig(c, x, y, w, h):
        s = 34
        for r in range(n):
            for k in range(n):
                bx, by = x + 20 + k * s, y + 4 + (n - 1 - r) * s
                c.setStrokeColor(colors.black); c.setFillColor(colors.HexColor('#fff8e1') if show[r][k] is not None else colors.white); c.rect(bx, by, s, s, 1, 1)
                c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 15)
                if (r, k) == (hr, hc): c.drawCentredString(bx + s / 2, by + 11, '?')
                elif show[r][k] is not None: c.drawCentredString(bx + s / 2, by + 11, str(show[r][k]))
    opts, a = mc(rng, str(ans), [str(x) for x in range(1, 5) if x != ans])
    return Q("Every row and every column has the numbers 1, 2, 3 and 4 exactly once. What number goes in the ?", opts, a,
             f"Look at the column of the ? : the other three numbers are there, so ? is the one missing: {ans}.", fig=fig, fig_h=n * 34 + 10)


# ---------------- VISUAL ----------------
@hard('Turn then flip')
def v3_twostep(rng, lv):
    n = 3 if lv == 4 else 4
    for _ in range(100):
        g = rand_grid(rng, n, 3)
        corr = flipH(rot90(g)); alts = [rot90(flipH(g)), rot90(g), flipH(g), flipV(g), rot90(rot90(g))]
        if len({g, corr, *alts[:3]}) >= 5 and len(set(alts) - {corr}) >= 3: break
    else: raise ValueError
    opts, a = mc(rng, corr, [w for w in dict.fromkeys(alts) if w != corr])
    return Q("Step 1: turn the picture a quarter-turn clockwise (to the right).  Step 2: flip the result left to right.  Which option shows the final picture?", opts, a,
             "Do step 1 first (the left column becomes the top row), then reverse every row for step 2.",
             fig=lambda c, x, y, w, h: grid(c, x, y + 4, 84, h - 8, g), fig_h=94,
             od=lambda c, x, y, w, h, gg: grid(c, x, y, w, h, gg), opt_h=64, opt_w=64)


@hard('Make it symmetrical')
def v3_symmetry(rng, lv):
    n = 6; half = n // 2
    for _ in range(100):
        L = [[rng.random() < (.4 if lv == 4 else .5) for _ in range(half)] for _ in range(n)]
        lit = [(r, c) for r in range(n) for c in range(half) if L[r][c]]
        if len(lit) >= 7: break
    miss = rng.sample(lit, rng.randint(2, 4 if lv == 4 else 6)); ans = len(miss)
    R = {(r, n - 1 - c) for r, c in lit if (r, c) not in miss}

    def fig(c, x, y, w, h):
        s = 26; ox = x + 20
        for r in range(n):
            for k in range(n):
                on = L[r][k] if k < half else (r, k) in R
                c.setFillColor(COL[1] if on else colors.white); c.setStrokeColor(colors.black); c.rect(ox + k * s, y + 4 + (n - 1 - r) * s, s, s, 1, 1)
        c.setStrokeColor(colors.red); c.setDash(4, 3); c.line(ox + half * s, y, ox + half * s, y + 8 + n * s); c.setDash()
    opts, a = mc(rng, str(ans), [str(x) for x in nums_near(rng, ans, (1, 2, 3, 4), 1)])
    return Q("Fold along the red dotted line. How many more squares must be coloured so the right side is the mirror image of the left?", opts, a,
             f"Every blue square on the left needs a matching blue square on the right. {ans} are missing.", fig=fig, fig_h=n * 26 + 12)


@hard('Cube towers')
def v3_cubes(rng, lv):
    n = 3; hs = [[rng.randint(0, 4 if lv == 4 else 6) for _ in range(n)] for _ in range(n)]
    mode = rng.choice(['all', 'row', 'col']); ri = rng.randrange(n)
    if mode == 'all': ans = sum(map(sum, hs)); q = "How many cubes are there in all?"; why = f"Add one row at a time, then add the rows: {' + '.join(str(sum(r)) for r in hs)} = {ans}."
    elif mode == 'row': ans = sum(hs[ri]); q = f"How many cubes are in row {ri + 1} (counting from the top)?"; why = f"Row {ri + 1}: {' + '.join(map(str, hs[ri]))} = {ans}."
    else: ans = sum(hs[r][ri] for r in range(n)); q = f"How many cubes are in column {ri + 1} (counting from the left)?"; why = f"Column {ri + 1}: {' + '.join(str(hs[r][ri]) for r in range(n))} = {ans}."

    def fig(c, x, y, w, h):
        s = 40
        for r in range(n):
            for k in range(n):
                bx, by = x + 20 + k * s, y + 6 + (n - 1 - r) * s
                c.setStrokeColor(colors.black); c.setFillColor(colors.HexColor('#e8f5e9')); c.rect(bx, by, s, s, 1, 1)
                c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 16); c.drawCentredString(bx + s / 2, by + 13, str(hs[r][k]))
        c.setFont('Helvetica', 9); c.drawString(x + 20 + n * s + 14, y + n * s / 2, 'Each number = how many cubes are stacked on that square')
    return num_q(rng, "This is a view from above of stacks of cubes. " + q, ans, why, (1, 2, 3, 4, 5), lo=0, fig=fig, fig_h=n * 40 + 14)


@hard('Count the squares')
def v3_squares(rng, lv):
    n = 3 if lv == 4 else 4; ans = sum((n - k + 1) ** 2 for k in range(1, n + 1))

    def fig(c, x, y, w, h):
        s = 34
        for r in range(n):
            for k in range(n):
                c.setStrokeColor(colors.black); c.setFillColor(colors.white); c.rect(x + 20 + k * s, y + 4 + r * s, s, s, 1, 1)
    return num_q(rng, f"How many squares of ALL sizes can you find in this {n} x {n} grid?  (Big squares made of small ones count too.)", ans,
                 "Count each size: " + ' + '.join(f"{(n - k + 1) ** 2} ({k}x{k})" for k in range(1, n + 1)) + f" = {ans}.", (1, 2, 4, 5, 3), fig=fig, fig_h=n * 34 + 10)


@hard('Next in the row')
def v3_shapeseq(rng, lv):
    kinds = rng.sample(range(5), 3); cols = rng.sample(range(6), 2); seq = [(kinds[i % 3], cols[i % 2], 1 + i % 4, 0) for i in range(6)]
    ans = seq[5]
    for _ in range(50):  # decoys differ from the answer in 1 or 2 ways and from each other, so no option is the "centre"
        w = [mutate(rng, ans, rng.randint(1, 2), kinds, cols) for _ in range(3)]
        if len(set(w) | {ans}) == 4: break
    opts, a = mc(rng, ans, w)

    def fig(c, x, y, w_, h):
        s = 56
        for i in range(5):
            c.setStrokeColor(colors.lightgrey); c.rect(x + i * s, y + 4, s, s); cell(c, x + i * s, y + 4, s, s, seq[i])
        qmark(c, x + 5 * s, y + 4, s, s)
    return Q("Three things are changing at the same time: the shape, the colour and how many. What comes in the box with the ?", opts, a,
             "Shape repeats every 3, colour every 2, and the count goes 1,2,3,4 then starts again.", fig=fig, fig_h=70,
             od=lambda c, x, y, w_, h, sp: cell(c, x, y, w_, h, sp), opt_h=56, opt_w=70)


@hard('Matrix puzzle')
def v3_matrix(rng, lv):
    kinds = rng.sample(range(5), 3); cols = rng.sample(range(6), 3)
    spec = lambda r, c_: (kinds[r], cols[c_], 1 + (r + c_) % 3, 0)
    hr, hc = rng.randrange(3), rng.randrange(3); ans = spec(hr, hc)
    for _ in range(50):
        w = [mutate(rng, ans, rng.randint(1, 2), kinds, cols) for _ in range(3)]
        if len(set(w) | {ans}) == 4: break
    opts, a = mc(rng, ans, w)

    def fig(c, x, y, w_, h):
        s = 54
        for r in range(3):
            for k in range(3):
                bx, by = x + k * s, y + 4 + (2 - r) * s
                if (r, k) == (hr, hc): qmark(c, bx, by, s, s)
                else: c.setStrokeColor(colors.lightgrey); c.rect(bx, by, s, s); cell(c, bx, by, s, s, spec(r, k))
    return Q("Which picture completes the grid? Look at the shape, the colour and the number of shapes.", opts, a,
             "Each row has its own shape. Each column has its own colour. The number of shapes goes up by one as you move along (1,2,3 then back to 1).",
             fig=fig, fig_h=170, od=lambda c, x, y, w_, h, sp: cell(c, x, y, w_, h, sp), opt_h=56, opt_w=70)


@hard('Two clues, two unknowns')
def n3_scales(rng, lv):
    st, ci = rng.randint(2, 9), rng.randint(2, 9); sym = rng.sample(['★', '■', '▲', '●'], 2)
    if lv == 4: e1, e2 = f"2 {sym[0]} + 1 {sym[1]} = {2 * st + ci}", f"1 {sym[0]} + 1 {sym[1]} = {st + ci}"
    else: e1, e2 = f"3 {sym[0]} + 2 {sym[1]} = {3 * st + 2 * ci}", f"1 {sym[0]} + 1 {sym[1]} = {st + ci}"
    how = "Take line 2 away from line 1 and what is left is " if lv == 4 else "Double line 2, then take it away from line 1 and what is left is "
    return traps(rng, st, [ci, st + ci, 2 * st, st + 1, ci + 1, st - 1, st + 2, 3 * st], f"{e1}      {e2}\nWhat is the value of {sym[0]}?",
                 f"Compare the two lines. {how}1 {sym[0]} = {st}.")


@hard('Consecutive numbers')
def n3_consec(rng, lv):
    if lv == 4 or rng.random() < .5:
        a = rng.randint(5, 40); tot = 3 * a + 3
        return traps(rng, a + 2, [a, a + 1, a + 3, tot // 3 + 2 if tot // 3 + 2 != a + 2 else a - 1, a - 1], f"Three numbers that come one after another (like 7, 8, 9) add up to {tot}. What is the biggest of the three?",
                     f"The middle number is {tot} / 3 = {a + 1}. The numbers are {a}, {a + 1}, {a + 2}. The biggest is {a + 2}.")
    a = rng.randrange(4, 40, 2); tot = 4 * a + 12
    return traps(rng, a, [a + 2, a + 4, a + 6, tot // 4, tot // 4 - 2], f"Four even numbers that come one after another (like 4, 6, 8, 10) add up to {tot}. What is the smallest of the four?",
                 f"Four numbers: a + (a+2) + (a+4) + (a+6) = 4a + 12 = {tot}, so 4a = {tot - 12}, a = {a}.")


@hard('Remainders')
def n3_remainder(rng, lv):
    for _ in range(100):
        m1, m2 = rng.choice([(3, 4), (3, 5), (4, 5), (2, 3), (3, 7)]); r1, r2 = rng.randrange(1, m1), rng.randrange(1, m2); lo = rng.randrange(5, 30 if lv == 4 else 60)
        n = next((x for x in range(lo + 1, lo + 200) if x % m1 == r1 and x % m2 == r2), None)
        if n and n - lo <= 60: break
    else: raise ValueError
    both = [x for x in range(lo + 1, n) if x % m1 == r1 or x % m2 == r2][:3]
    bad = both + [n + m1, n + m2, n - m1 if n - m1 > lo else n + m1 * m2]
    return traps(rng, n, bad, f"What is the smallest number bigger than {lo} that leaves {r1} when divided by {m1} AND leaves {r2} when divided by {m2}?",
                 f"List the numbers that leave {r1} when divided by {m1}, and those that leave {r2} when divided by {m2}. The first number in both lists after {lo} is {n}.")


@hard('Handshakes')
def n3_handshake(rng, lv):
    n = rng.randint(4, 8) if lv == 4 else rng.randint(7, 11); ans = n * (n - 1) // 2
    return traps(rng, ans, [n * (n - 1), n - 1, n * n, ans + n, ans - n, 2 * n], f"{n} friends meet. Each friend shakes hands once with every other friend. How many handshakes are there altogether?",
                 f"Each of the {n} shakes {n - 1} hands, that is {n} x {n - 1} = {n * (n - 1)}, but every handshake was counted twice, so {ans}.")


DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
REL = {-2: 'the day before yesterday', -1: 'yesterday', 1: 'tomorrow', 2: 'the day after tomorrow'}


@hard('Days of the week')
def a3_days(rng, lv):
    if lv >= 5:  # find today first, then count past a whole week
        back, ahead, d0 = rng.randint(2, 4), rng.randint(8, 20), rng.randrange(7); ans = (d0 + back + ahead) % 7
        opts, a = mc(rng, DAYS[ans], [DAYS[(ans + x) % 7] for x in rng.sample([1, -1, 2, -2, 3], 3)])
        return Q(f"{back} days ago was {DAYS[d0]}. What day will it be {ahead} days from today?", opts, a,
                 f"Today is {DAYS[(d0 + back) % 7]}. The days repeat every 7, so count on {ahead % 7} from today: {DAYS[ans]}.")
    known = rng.choice([-2, -1, 1, 2]); d0 = rng.randrange(7); today = (d0 - known) % 7
    ask = rng.choice([x for x in (-1, 1, 2, 3, 4, 5, -3) if x != known]); ans = (today + ask) % 7
    when = {-3: 'was 3 days ago', -1: 'was yesterday', 1: 'is tomorrow', 2: 'is the day after tomorrow', 3: 'is 3 days from today', 4: 'is 4 days from today', 5: 'is 5 days from today'}[ask]
    opts, a = mc(rng, DAYS[ans], [DAYS[(ans + d) % 7] for d in rng.sample([1, -1, 2, -2, 3], 3)])
    verb = 'was' if known < 0 else 'is'
    return Q(f"{REL[known].capitalize()} {verb} {DAYS[d0]}. What day {when}?", opts, a, f"Work out today first: it is {DAYS[today]}. Then count on or back to get {DAYS[ans]}.")


@hard('Weigh it up')
def a3_weigh(rng, lv):
    x, y = rng.randint(2, 4), rng.randint(2, 5); w = rng.randint(2, 6)
    if lv == 4:
        ans = x * y; txt = f"On a balance, 1 melon weighs the same as {x} apples. 1 apple weighs the same as {y} grapes. How many grapes weigh the same as 1 melon?"
        return traps(rng, ans, [x + y, x, y, x * y + y, x * y - x, x * y * 2, x * y + x, x * y - y], txt, f"1 melon = {x} apples, and each apple = {y} grapes, so {x} x {y} = {ans} grapes.")
    ans = x * y * w; txt = f"1 melon weighs the same as {x} apples. 1 apple weighs the same as {y} plums. 1 plum weighs {w} grams. How many grams does 1 melon weigh?"
    return traps(rng, ans, [x * y, x * w, y * w, x + y + w, x * y + w, x * y * w + w, x * y * w - w, x * y * w * 2], txt, f"1 melon = {x} apples = {x * y} plums, and each plum is {w} g: {x * y} x {w} = {ans} g.")


@hard('Seating plan')
def a3_seating(rng, lv):
    n = 6 if lv >= 5 else 5; lo, hi, need = (10, 14, 5) if lv >= 5 else (5, 6, 4)
    people = rng.sample(NAMES, n)
    for _ in range(300):
        order = rng.sample(people, n); pos = {p: i for i, p in enumerate(order)}; cl = []
        for _ in range(rng.randint(lo, hi)):
            t = rng.choice(['end', 'next', 'left', 'between']); a_, b_, c_ = rng.sample(people, 3)
            if t == 'end' and pos[a_] in (0, n - 1): cl.append((f"{a_} sits at one end of the row.", lambda o, a_=a_: o.index(a_) in (0, n - 1)))
            elif t == 'next' and abs(pos[a_] - pos[b_]) == 1: cl.append((f"{a_} sits right next to {b_}.", lambda o, a_=a_, b_=b_: abs(o.index(a_) - o.index(b_)) == 1))
            elif t == 'left' and pos[a_] < pos[b_]: cl.append((f"{a_} sits somewhere to the left of {b_}.", lambda o, a_=a_, b_=b_: o.index(a_) < o.index(b_)))
            elif t == 'between' and abs(pos[b_] - pos[c_]) == 2 and pos[a_] * 2 == pos[b_] + pos[c_]:
                cl.append((f"{a_} sits right next to both {b_} and {c_}, in the middle.", lambda o, a_=a_, b_=b_, c_=c_: o.index(a_) * 2 == o.index(b_) + o.index(c_) and abs(o.index(b_) - o.index(c_)) == 2))
        sols = [o for o in itertools.permutations(people) if all(f(o) for _, f in cl)]
        if len(cl) >= need and len(sols) == 1: break
    else: raise ValueError
    seat = rng.randrange(n); ans = order[seat]
    opts, a = mc(rng, ans, [p for p in people if p != ans])
    return Q(f"{'Six' if n == 6 else 'Five'} children sit in a row of seats 1 to {n}, from left to right.\n" + "  ".join(t for t, _ in cl) + f"\nWho sits in seat {seat + 1}?", opts, a,
             "Try the clues one by one and cross out places that cannot work. Only one order fits all the clues: " + ", ".join(order) + ".")


@hard('See-through sheets')
def v3_overlay(rng, lv):
    n = 3 if lv == 4 else 4
    for _ in range(100):
        A = tuple(tuple(rng.random() < .4 for _ in range(n)) for _ in range(n)); B = tuple(tuple(rng.random() < .4 for _ in range(n)) for _ in range(n))
        f = lambda op: tuple(tuple(op(a_, b_) for a_, b_ in zip(ra, rb)) for ra, rb in zip(A, B))
        OR, XOR, AND, NOR = f(lambda a_, b_: a_ or b_), f(lambda a_, b_: a_ != b_), f(lambda a_, b_: a_ and b_), f(lambda a_, b_: not (a_ or b_))
        if len({OR, XOR, AND, NOR, A, B}) >= 5: break
    else: raise ValueError
    wr = [x for x in dict.fromkeys([XOR, AND, NOR, A, B]) if x != OR]; rng.shuffle(wr)
    g2 = lambda g: tuple(tuple(2 if v else 0 for v in r) for r in g)
    opts, a = mc(rng, g2(OR), [g2(x) for x in wr])

    def fig(c, x, y, w, h):
        grid(c, x + 10, y + 4, 80, h - 8, g2(A)); c.setFont('Helvetica-Bold', 18); c.setFillColor(colors.black); c.drawString(x + 100, y + h / 2 - 6, '+')
        grid(c, x + 120, y + 4, 80, h - 8, g2(B)); c.setFont('Helvetica', 10); c.drawString(x + 215, y + h / 2 - 4, 'Sheet 1 (left) is placed on top of sheet 2 (right).')
    return Q("Both sheets are see-through. A blue square on either sheet can be seen. Which picture do you see when sheet 1 is placed on sheet 2?", opts, a,
             "A square is blue if it is blue on sheet 1 OR on sheet 2 (or both).", fig=fig, fig_h=94,
             od=lambda c, x, y, w, h, gg: grid(c, x, y, w, h, gg), opt_h=64, opt_w=64)


@hard('Robot on the grid')
def v3_robot(rng, lv):
    n = 5; steps = 6 if lv == 4 else 9
    for _ in range(300):
        r0, c0 = rng.randrange(n), rng.randrange(n); r, c_ = r0, c0; cmds = []
        for _ in range(40):
            d = rng.choice('UDLR'); dr, dc = {'U': (-1, 0), 'D': (1, 0), 'L': (0, -1), 'R': (0, 1)}[d]
            if 0 <= r + dr < n and 0 <= c_ + dc < n and (not cmds or {'U': 'D', 'D': 'U', 'L': 'R', 'R': 'L'}[d] != cmds[-1]): r, c_ = r + dr, c_ + dc; cmds.append(d)
            if len(cmds) == steps: break
        if len(cmds) == steps and (r, c_) != (r0, c0): break
    else: raise ValueError
    nm_ = lambda rr, cc: f"{'ABCDE'[rr]}{cc + 1}"; ans = nm_(r, c_)
    cand = [nm_(rr, cc) for rr in range(n) for cc in range(n) if 1 <= abs(rr - r) + abs(cc - c_) <= 2]; rng.shuffle(cand)
    opts, a = mc(rng, ans, cand)

    def fig(cv, x, y, w, h):
        s = 30
        for rr in range(n):
            for cc in range(n):
                bx, by = x + 30 + cc * s, y + 4 + (n - 1 - rr) * s
                cv.setStrokeColor(colors.black); cv.setFillColor(colors.HexColor('#ffe082') if (rr, cc) == (r0, c0) else colors.white); cv.rect(bx, by, s, s, 1, 1)
                if (rr, cc) == (r0, c0): cv.setFillColor(colors.black); cv.setFont('Helvetica-Bold', 14); cv.drawCentredString(bx + s / 2, by + 9, 'S')
        cv.setFillColor(colors.black); cv.setFont('Helvetica-Bold', 10)
        for i in range(n): cv.drawCentredString(x + 30 + i * s + s / 2, y + 4 + n * s + 3, str(i + 1)); cv.drawString(x + 14, y + 4 + (n - 1 - i) * s + 11, 'ABCDE'[i])
    return Q(f"A robot starts on the square marked S. U = up one square, D = down one, L = left one, R = right one.\nThe robot follows:  {' '.join(cmds)}\nWhich square does it stop on?", opts, a,
             "Follow the moves one at a time on the grid: " + " ".join(cmds) + f". The robot ends on {ans}.", fig=fig, fig_h=n * 30 + 22)


HARD = {
    'Numerical Ability': [n3_twostep, n3_unknown, n3_series2, n3_magic, n3_age, n3_digits, n3_time, v3_cubes, n3_scales, n3_consec, n3_remainder, n3_handshake],
    'Analytical Thinking': [a3_order, a3_truth, a3_code, a3_letters, a3_ifthen, a3_chain, a3_latin, a3_days, a3_weigh, a3_seating, n3_series2],
    'Visual': [v3_twostep, v3_symmetry, v3_cubes, v3_squares, v3_shapeseq, v3_matrix, v3_overlay, v3_robot],
}
