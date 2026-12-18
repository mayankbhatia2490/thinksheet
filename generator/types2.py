"""Picture-based question types (use emoji PNGs in ../assets/emoji, Apache-2.0 Noto Emoji)."""
import itertools, math, os
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.utils import ImageReader
from make_sheets import Q, mc, nums_near, pick3, COL, frame, shape, poly, qmark, NAMES

ASSET = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'emoji')
AVAIL = {f[:-4] for f in os.listdir(ASSET) if f.endswith('.png')} if os.path.isdir(ASSET) else set()
A = lambda *n: [x for x in n if x in AVAIL]

LAND = A('dog', 'cat', 'cow', 'pig', 'horse', 'sheep', 'elephant', 'giraffe', 'camel', 'zebra', 'mouse', 'hamster', 'rabbit', 'fox', 'bear', 'panda', 'tiger', 'lion', 'monkey', 'koala')
SEA = A('fish', 'tropicalfish', 'dolphin', 'whale', 'octopus', 'crab', 'turtle')
BIRDS = A('bird', 'chicken', 'chick', 'duck', 'owl', 'penguin', 'parrot')
FRUIT = A('apple', 'pear', 'orange', 'lemon', 'banana', 'watermelon', 'strawberry', 'peach', 'pineapple', 'mango', 'cherries')
VEG = A('carrot', 'corn', 'tomato')
LANDV = A('car', 'bus', 'train', 'bicycle', 'tractor', 'firetruck')
AIRV = A('plane', 'helicopter', 'rocket')
FOOD = A('cookie', 'donut', 'cake', 'burger', 'pizza', 'icecream', 'bread', 'cheese')
ANIM = LAND + SEA + BIRDS
COUNTABLE = A('dog', 'cat', 'cow', 'pig', 'horse', 'rabbit', 'bear', 'lion', 'duck', 'chicken', 'frog', 'apple', 'banana', 'star', 'balloon', 'car', 'bus', 'heart', 'tree', 'flower', 'cookie', 'football')

NICE = {'tropicalfish': 'tropical fish', 'icecream': 'ice cream', 'tshirt': 't-shirt', 'firetruck': 'fire truck', 'football': 'football'}
PL = {'mouse': 'mice', 'fish': 'fish', 'sheep': 'sheep', 'butterfly': 'butterflies', 'strawberry': 'strawberries', 'cherries': 'cherries', 'grapes': 'grapes', 'tropicalfish': 'tropical fish'}
nm = lambda n: NICE.get(n, n)
pl = lambda n: PL.get(n) or (nm(n) + ('es' if nm(n).endswith(('s', 'x', 'ch', 'sh')) else 's'))
_img, _sil = {}, {}


def _path(n): return os.path.join(ASSET, n + '.png')


def pic(c, name, cx, cy, s, flip=False, flipv=False, sil=False, rot=0):
    d = _sil if sil else _img
    if name not in d:
        if sil:
            im = Image.open(_path(name)).convert('RGBA'); b = Image.new('RGBA', im.size, (45, 45, 55, 255)); b.putalpha(im.split()[3]); d[name] = ImageReader(b)
        else: d[name] = ImageReader(_path(name))
    c.saveState(); c.translate(cx, cy); c.rotate(rot); c.scale(-1 if flip else 1, -1 if flipv else 1)
    c.drawImage(d[name], -s / 2, -s / 2, s, s, mask='auto'); c.restoreState()


def fit(c, name, x, y, w, h, k=.8, **kw): pic(c, name, x + w / 2, y + h / 2, min(w, h) * k, **kw)


def asym(name):
    a = Image.open(_path(name)).convert('RGBA').split()[3].resize((32, 32)); b = a.transpose(Image.FLIP_LEFT_RIGHT)
    pa, pb = list(a.getdata()), list(b.getdata())
    return sum(abs(p - q) for p, q in zip(pa, pb)) / max(1, sum(pa))


ASYM = [n for n in ANIM + LANDV + AIRV if n in AVAIL and asym(n) > .35]
od_pic = lambda c, x, y, w, h, n: fit(c, n, x, y, w, h, .86)
od_txt = None


def scatter(rng, counts_by_kind, w, h, r):
    pts = []
    for k, n in counts_by_kind:
        for _ in range(n):
            for _ in range(500):
                p = (rng.randint(r, w - r), rng.randint(r, h - r))
                if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > (r * 2.1) ** 2 for q, _k in pts): break
            else: return None
            pts.append((p, k))
    rng.shuffle(pts); return pts


# ---------------- VISUAL ----------------
def v_hidden(rng, lv):
    ans = rng.choice(ANIM); grp = next(g for g in (LAND, SEA, BIRDS) if ans in g)
    opts, a = mc(rng, ans, rng.sample([x for x in (grp if lv >= 2 else ANIM) if x != ans], 3))
    nb = 4 if lv < 3 else 5

    def fig(c, x, y, w, h):
        s = 118; bx, by = x + 8, y + 4
        c.setFillColor(colors.HexColor('#f4efe4')); c.rect(bx, by, s, s, 0, 1); pic(c, ans, bx + s / 2, by + s / 2, s * .96)
        bh = 13 if nb == 4 else 12
        for i in range(nb):
            c.setFillColor(colors.HexColor('#7a4b2a')); c.setStrokeColor(colors.HexColor('#4a2b14'))
            c.rect(bx - 3, by + (i + .5) * s / nb - bh / 2, s + 6, bh, 1, 1)
    return Q("Can you guess the hidden animal from the question image?", opts, a, f"It is a {nm(ans)}.", fig=fig, fig_h=130, od=od_pic, opt_h=70, opt_w=70)


LETTERS = {'L': [(0, 1), (0, 0), (1, 0)], 'V': [(0, 1), (.5, 0), (1, 1)], 'Z': [(0, 1), (1, 1), (0, 0), (1, 0)],
           'N': [(0, 0), (0, 1), (1, 0), (1, 1)], 'M': [(0, 0), (0, 1), (.5, .35), (1, 1), (1, 0)], 'W': [(0, 1), (.25, 0), (.5, .6), (.75, 0), (1, 1)]}


def v_dots(rng, lv):
    L = rng.choice(list(LETTERS)); vs = [(40 + px * 150, 22 + py * 100) for px, py in LETTERS[L]]
    pts = list(vs)
    while len(pts) < len(vs) + (5 if lv < 3 else 8):
        p = (rng.randint(10, 290), rng.randint(10, 140))
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 > 26 ** 2 for q in pts): pts.append(p)
    lab = list(range(1, len(pts) + 1)); rng.shuffle(lab); order = lab[:len(vs)]
    opts, a = mc(rng, L, rng.sample([x for x in LETTERS if x != L], 3))

    def fig(c, x, y, w, h):
        c.setFillColor(colors.black); c.setFont('Helvetica', 11)
        for (px, py), n in zip(pts, lab):
            c.circle(x + px, y + py, 2.6, 1, 1); c.drawString(x + px + 5, y + py + 3, str(n))
    return Q(f"If the dots numbered {'-'.join(map(str, order))} are joined in this order, which letter will they form?", opts, a,
             f"Joining the dots {'-'.join(map(str, order))} draws the letter {L}.", fig=fig, fig_h=150)


def chopped(w, h, k, chop):
    cs = [('TL', (0, h)), ('TR', (w, h)), ('BR', (w, 0)), ('BL', (0, 0))]; pts = []
    for i, (n, (cx, cy)) in enumerate(cs):
        if n in chop:
            px, py = cs[i - 1][1]; nx, ny = cs[(i + 1) % 4][1]
            for tx, ty in ((px, py), (nx, ny)):
                d = math.hypot(tx - cx, ty - cy); pts.append((cx + (tx - cx) * k / d, cy + (ty - cy) * k / d))
        else: pts.append((cx, cy))
    return pts


def v_cut(rng, lv):
    corners = ['TL', 'TR', 'BR', 'BL']; n = 1 if lv == 1 else 2
    cut = tuple(sorted(rng.sample(corners, n))); k = 26
    combos = [tuple(sorted(x)) for x in itertools.combinations(corners, n) if tuple(sorted(x)) != cut]
    rng.shuffle(combos); opts, a = mc(rng, cut, combos[:3])
    W_, H_ = 96, 64

    def shp(c, x, y, chop, dashed):
        pts = chopped(W_, H_, k, [] if dashed else chop)
        c.setFillColor(colors.HexColor('#fff8e1') if not dashed else colors.white); c.setStrokeColor(colors.black); c.setLineWidth(1.3)
        p = c.beginPath(); p.moveTo(x + pts[0][0], y + pts[0][1])
        for q in pts[1:]: p.lineTo(x + q[0], y + q[1])
        p.close(); c.drawPath(p, 1, 1)
        if dashed:
            c.setStrokeColor(colors.red); c.setDash(4, 3)
            for ch in chop:
                for (qa, qb) in [(chopped(W_, H_, k, [ch])[i], chopped(W_, H_, k, [ch])[i + 1]) for i in range(4) if corners.index(ch) == (i - 0) or False][:0]: pass
            for ch in chop:
                cp = chopped(W_, H_, k, [ch]); i = corners.index(ch); idx = sum(1 for cc in corners[:i] if cc == ch) + i
                c.line(x + cp[i][0], y + cp[i][1], x + cp[i + 1][0], y + cp[i + 1][1])
            c.setDash()
        c.setLineWidth(1)
    return Q("The paper sheet given below is cut along the dotted line(s). How will the remaining sheet look?", opts, a,
             "Each dotted line cuts off one corner; the remaining sheet loses exactly those corners.",
             fig=lambda c, x, y, w, h: shp(c, x + 10, y + 12, list(cut), True), fig_h=88,
             od=lambda c, x, y, w, h, ch: shp(c, x + 4, y + 4, list(ch), False), opt_h=76, opt_w=108)


def v_fold(rng, lv):
    folds = 1 if lv == 1 else rng.choice([1, 2] if lv == 2 else [1, 2, 3]); ans = 2 ** folds
    opts, a = mc(rng, str(ans), [str(x) for x in (1, 2, 3, 4, 6, 8) if x != ans])

    def fig(c, x, y, w, h):
        c.setFillColor(colors.HexColor('#fff8e1')); c.setStrokeColor(colors.black); c.rect(x + 20, y + 10, 90, 60, 1, 1)
        c.setStrokeColor(colors.red); c.setDash(4, 3); c.line(x + 20, y + 40, x + 110, y + 40); c.setDash()
        c.setFillColor(colors.white); c.setStrokeColor(colors.black); c.circle(x + 80, y + 55, 6, 1, 1)
        c.setFillColor(colors.black); c.setFont('Helvetica', 10); c.drawString(x + 125, y + 38, f"folded {folds} time{'s' if folds > 1 else ''} in half, then 1 hole punched")
    return Q(f"A sheet of paper is folded in half {folds} time{'s' if folds > 1 else ''} and ONE hole is punched through all the layers. How many holes will the sheet have when it is opened out?", opts, a,
             f"Each fold doubles the layers of paper. {folds} fold{'s make' if folds > 1 else ' makes'} {ans} layers, so one punch makes {ans} holes.", fig=fig, fig_h=84)


def v_count_pics(rng, lv):
    for _ in range(20):
        kinds = rng.sample(COUNTABLE, 3); cnt = [(k, rng.randint(2, 3 + 2 * lv)) for k in kinds]
        tgt = kinds[0]; cnt[0] = (tgt, rng.randint(3, 4 + 3 * lv))
        pts = scatter(rng, cnt, 330, 150, 16)
        if pts: break
    else: raise ValueError('scatter')
    ans = cnt[0][1]; opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3, 4), 1))

    def fig(c, x, y, w, h):
        frame(c, x, y + 4, 330, 150)
        for (px, py), k in pts: pic(c, k, x + px, y + 4 + py, 30)
    return Q(f"How many {pl(tgt)} are there in the picture?", [str(o) for o in opts], a, f"Count each one carefully: there are {ans} {pl(tgt)}.", fig=fig, fig_h=162)


def v_mirror_pic(rng, lv):
    k = 2 if lv < 3 else 3; items = rng.sample(ASYM, k)
    fl = lambda it: tuple((n, not f) for n, f in it)
    base = tuple((n, False) for n in items); corr = fl(base)[::-1]
    wr = [fl(base), base[::-1], base, tuple((n, f) for n, f in fl(base)[::-1])[:0] or base]
    wr = [w for w in dict.fromkeys(wr) if w != corr]
    opts, a = mc(rng, corr, wr)

    def row(c, x, y, w, h, it):
        s = min(h * .8, w / len(it) * .85)
        for i, (n, f) in enumerate(it): pic(c, n, x + (i + .5) * w / len(it), y + h / 2, s, flip=f)
    return Q("Which option shows the mirror image of the picture (mirror placed on the right side)?", opts, a,
             "A mirror flips every picture AND reverses their order left to right.",
             fig=lambda c, x, y, w, h: row(c, x + 4, y + 4, 40 * k + 20, h - 8, base), fig_h=70, od=row, opt_h=64, opt_w=40 * k + 30)


def v_shadow(rng, lv):
    ans = rng.choice(ASYM); other = rng.choice([x for x in ASYM if x != ans])
    wr = [(ans, True), (other, False), (other, True)]  # every animal appears facing both ways, so "the pair" gives nothing away
    opts, a = mc(rng, (ans, False), wr)
    return Q("Which of the shadows given below matches the picture?", opts, a, f"Look at the shape and which way it faces: the {nm(ans)} faces the same way as in the picture.",
             fig=lambda c, x, y, w, h: pic(c, ans, x + 60, y + 52, 96), fig_h=110,
             od=lambda c, x, y, w, h, d: fit(c, d[0], x, y, w, h, .86, sil=True, flip=d[1]), opt_h=70, opt_w=70)


def v_path(rng, lv):
    n = 5
    for _ in range(100):
        sx, sy = rng.randrange(n), rng.randrange(n); x, y = sx, sy; mv = []
        for _ in range(rng.randint(3, 3 + lv)):
            d = rng.choice('RLUD'); k = rng.randint(1, 3); dx, dy = {'R': (k, 0), 'L': (-k, 0), 'U': (0, k), 'D': (0, -k)}[d]
            if 0 <= x + dx < n and 0 <= y + dy < n and (not mv or mv[-1][0] != d): mv.append((d, k)); x, y = x + dx, y + dy
        if len(mv) >= 3 and (x, y) != (sx, sy): break
    cells = [(a, b) for a in range(n) for b in range(n) if (a, b) not in ((sx, sy), (x, y))]; rng.shuffle(cells)
    pos = dict(zip('ABCD', [(x, y)] + cells[:3])); inv = {v: k for k, v in pos.items()}
    letters = list(pos); order = letters[:]; rng.shuffle(order); ans = 'A'
    opts, a = mc(rng, 'A', ['B', 'C', 'D']); relabel = dict(zip('ABCD', rng.sample('ABCD', 4)))
    pos2 = {relabel[k]: v for k, v in pos.items()}; ansl = relabel['A']; opts2 = [ansl] + [relabel[k] for k in 'BCD']
    opts, a = mc(rng, ansl, opts2[1:]); opts = sorted(opts); a = opts.index(ansl)
    W_ = {'R': 'right', 'L': 'left', 'U': 'up', 'D': 'down'}; s = 30
    txt = "Rover starts at the star and moves: " + ', then '.join(f"{k} step{'s' if k > 1 else ''} {W_[d]}" for d, k in mv) + ". Where does Rover stop?"

    def fig(c, ox, oy, w, h):
        for a_ in range(n):
            for b in range(n):
                c.setFillColor(colors.white); c.setStrokeColor(colors.grey); c.rect(ox + a_ * s, oy + 4 + b * s, s, s, 1, 1)
        shape(c, 3, ox + (sx + .5) * s, oy + 4 + (sy + .5) * s, 11, COL[3])
        for l, (a_, b) in pos2.items():
            c.setFillColor(colors.HexColor('#e3f2fd')); c.circle(ox + (a_ + .5) * s, oy + 4 + (b + .5) * s, 10, 1, 1)
            c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 11); c.drawCentredString(ox + (a_ + .5) * s, oy + 4 + (b + .5) * s - 4, l)
    return Q(txt, opts, a, "Follow each move on the grid: " + ', '.join(f"{d}{k}" for d, k in mv) + f" ends at {ansl}.", fig=fig, fig_h=160)


def v_odd_pic(rng, lv):
    pairs = [(LAND, SEA, 'land animals', 'a water animal'), (FRUIT, VEG, 'fruits', 'a vegetable'), (LANDV, AIRV, 'road/rail vehicles', 'a flying machine'),
             (BIRDS, LAND, 'birds', 'an animal that is not a bird'), (VEG, FRUIT, 'vegetables', 'a fruit')]
    if lv >= 2: pairs = [(BIRDS, LAND, 'birds', 'an animal that is not a bird'), (FRUIT, VEG, 'fruits', 'a vegetable')]  # only the closest groups
    pairs = [p for p in pairs if len(p[0]) >= 3 and len(p[1]) >= 1]; g, o, gn, on = rng.choice(pairs)
    three = rng.sample(g, 3); odd = rng.choice(o); items = three + [odd]; rng.shuffle(items)
    return Q("Which one does not belong with the others?", items, items.index(odd), f"{', '.join(nm(t) for t in three)} are {gn}; the {nm(odd)} is {on}.", od=od_pic, opt_h=70, opt_w=70)


def v_tile(rng, lv):
    k = 4 if lv >= 3 else 3
    pics = rng.sample(ANIM, k); cols = rng.sample(range(6) if lv == 1 else [0, 1, 2, 3, 5], k)  # no orange above level 1: its pale tile looks like red's
    spec = lambda r, c_: (pics[(r + c_) % 3], cols[(r - c_) % 3]) if k == 3 else (pics[r ^ c_], cols[r ^ (0, 2, 3, 1)[c_]])
    hr, hc = rng.randrange(k), rng.randrange(k); ans = spec(hr, hc)
    if lv == 1:
        wr = [spec(r, c_) for r in range(3) for c_ in range(3) if spec(r, c_) != ans]; rng.shuffle(wr)
    else:  # near misses, so both the animal and the colour have to be checked
        p2 = rng.choice([p for p in pics if p != ans[0]]); c2 = rng.choice([x for x in cols if x != ans[1]])
        wr = [(ans[0], c2), (p2, ans[1]), (p2, c2)]
    opts, a = mc(rng, ans, wr)

    def tile(c, x, y, w, h, sp):
        c.saveState(); c.setFillColor(colors.Color(*COL[sp[1]].rgb(), alpha=.28)); c.rect(x, y, w, h, 0, 1); c.restoreState()
        c.setStrokeColor(colors.grey); c.rect(x, y, w, h, 1, 0); fit(c, sp[0], x, y, w, h, .8)

    def fig(c, x, y, w, h):
        s = 54 if k == 3 else 41
        for r in range(k):
            for j in range(k):
                bx, by = x + j * s, y + 4 + (k - 1 - r) * s
                if (r, j) == (hr, hc): qmark(c, bx, by, s, s)
                else: tile(c, bx, by, s, s, spec(r, j))
    return Q("Which of the pictures will complete the pattern in the grid?", opts, a, "Each row and each column has every animal once, and every background colour once.", fig=fig, fig_h=170, od=tile, opt_h=60, opt_w=60)


# ---------------- ANALYTICAL ----------------
def cellp(c, x, y, w, h, sp):
    name, n = sp
    pos = {1: [(.5, .5)], 2: [(.3, .5), (.7, .5)], 3: [(.5, .72), (.28, .3), (.72, .3)], 4: [(.3, .7), (.7, .7), (.3, .3), (.7, .3)]}[n]
    s = min(w, h) * (.78 if n == 1 else .44)
    for px, py in pos: pic(c, name, x + w * px, y + h * py, s)


def a_pic_seq(rng, lv):
    pool = rng.sample(ANIM + FRUIT + LANDV, 3); t = rng.choice(['AB', 'AAB', 'ABC', 'ABB', 'grow'] if lv < 3 else ['ABC', 'ABAC', 'ABB', 'grow', 'AABB'])
    if t == 'grow':
        nm_ = pool[0]; seq = [(nm_, i + 1) for i in range(4)]; why = "One more picture each time."
        wr = [(nm_, k) for k in (1, 2, 3)] + [(pool[1], 4)]
    else:
        L = len(t); seq = [(pool[ord(t[i % L]) - 65], 1) for i in range(7 if L == 4 else 6)]; why = f"The pattern {t} repeats."
        wr = [(p, 1) for p in pool] + [(rng.choice([x for x in ANIM if x not in pool]), 1)]
    shown, ans = seq[:-1], seq[-1]; wr = [w for w in dict.fromkeys(wr) if w != ans]
    opts, a = mc(rng, ans, wr)

    def fig(c, x, y, w, h):
        s = min(58, (w - 10) / (len(shown) + 1))
        for i, sp in enumerate(shown): c.setStrokeColor(colors.lightgrey); c.rect(x + i * s, y + 4, s, s); cellp(c, x + i * s, y + 4, s, s, sp)
        qmark(c, x + len(shown) * s, y + 4, s, s)
    return Q("Find the image which will complete the sequence?", opts, a, why, fig=fig, fig_h=70, od=cellp, opt_h=60, opt_w=66)


def eq_fig(rows, pics, ask):
    def fig(c, x, y, w, h):
        ry = y + h - 30
        for lhs, rhs in rows + [(ask, None)]:
            cx = x + 10
            for i, k in enumerate(lhs):
                if i: c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 18); c.drawString(cx, ry + 4, '+'); cx += 22
                pic(c, pics[k], cx + 13, ry + 13, 28); cx += 30
            c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 20); c.drawString(cx + 6, ry + 4, '=')
            c.setFont('Helvetica-Bold', 22); c.drawString(cx + 34, ry + 3, '?' if rhs is None else str(rhs)); ry -= 38
    return fig


def a_picture_sum(rng, lv):
    pics = rng.sample(FRUIT, 3); a_, b_, c_ = rng.sample(range(1, 8), 3)
    if lv == 1: rows = [([0, 0], 2 * a_), ([0, 1], a_ + b_)]; ask = [1]; ans = b_
    elif lv == 2: rows = [([0, 0], 2 * a_), ([0, 1], a_ + b_), ([1, 2], b_ + c_)]; ask = [0, 1, 2]; ans = a_ + b_ + c_
    else: rows = [([0, 0, 0], 3 * a_), ([0, 1, 1], a_ + 2 * b_), ([1, 2, 2], b_ + 2 * c_)]; ask = [0, 1, 2]; ans = a_ + b_ + c_
    opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3, 4), 1))
    # line i is the first to show picture i, so each line gives one new value
    steps = ' '.join(f"Line {i + 1}: {' + '.join(str((a_, b_, c_)[j]) for j in idx)} = {total}, so {nm(pics[i])} = {(a_, b_, c_)[i]}." for i, (idx, total) in enumerate(rows))
    if len(ask) > 1: steps += f" Now add all three: {a_} + {b_} + {c_} = {ans}."
    return Q("Each picture stands for a number. What will come in place of '?'", [str(o) for o in opts], a,
             steps,
             fig=eq_fig(rows, pics, ask), fig_h=38 * (len(rows) + 1) + 6)


def a_balance(rng, lv):
    p = rng.sample(FRUIT, 3); x = rng.randint(2, 4); y = rng.randint(2, 3)
    # p0 = x * p1 ; p1 = y * p2  ->  p0 = x*y*p2
    ans = x * y if lv >= 2 else x
    rows = [(p[0], [p[1]] * x)] + ([(p[1], [p[2]] * y)] if lv >= 2 else [])
    ask = (p[0], p[2] if lv >= 2 else p[1]); opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3, 4), 1))

    def fig(c, ox, oy, w, h):
        ry = oy + h - 36
        for l, rs in rows + [None]:
            pass
    def fig2(c, ox, oy, w, h):
        ry = oy + h - 36
        for l, rs in rows:
            pic(c, l, ox + 24, ry + 16, 32); c.setFont('Helvetica-Bold', 22); c.setFillColor(colors.black); c.drawString(ox + 50, ry + 8, '=')
            for i, r in enumerate(rs): pic(c, r, ox + 90 + i * 30, ry + 16, 28)
            ry -= 40
        pic(c, ask[0], ox + 24, ry + 16, 32); c.drawString(ox + 50, ry + 8, '=')
        c.drawString(ox + 82, ry + 8, '?'); pic(c, ask[1], ox + 125, ry + 16, 28)
    return Q("Each line shows two sides that weigh the same. How many pictures should replace the '?' so both sides still weigh the same", [str(o) for o in opts], a,
             (f"1 {nm(p[0])} = {x} {pl(p[1])}, and each {nm(p[1])} = {y} {pl(p[2])}. So 1 {nm(p[0])} is {x} groups of {y}, which is {ans} {pl(p[2])}." if lv >= 2
              else f"The first line shows 1 {nm(p[0])} balancing {ans} {pl(p[1])}, so '?' is {ans}."), fig=fig2, fig_h=40 * (len(rows) + 1) + 6)


PAIRS = [(a, b) for a, b in (('rabbit', 'carrot'), ('monkey', 'banana'), ('mouse', 'cheese'), ('chicken', 'egg'), ('cow', 'milk'), ('bear', 'cookie')) if a in AVAIL and b in AVAIL]


GOES = {'rabbit': 'A rabbit likes carrots', 'monkey': 'A monkey likes bananas', 'mouse': 'A mouse likes cheese',
        'chicken': 'A chicken lays eggs', 'cow': 'A cow gives milk', 'bear': 'A bear likes cookies'}


def a_analogy_pic(rng, lv):
    (a1, b1), (a2, b2) = rng.sample(PAIRS, 2)
    shown, ans = [a1, b1, a2], b2
    if lv >= 3: shown, ans = [b1, a1, b2], a2  # turned round: food first, find the animal
    if lv == 1:
        others = [b for _, b in PAIRS if b != b2] + [x for x in FOOD if x != b2]; opts, a = mc(rng, b2, rng.sample(list(dict.fromkeys(others)), 3))
    else:  # every wrong choice belongs to another pair, so none can be ruled out at a glance
        opts, a = mc(rng, ans, [p[0 if lv >= 3 else 1] for p in PAIRS if p[0 if lv >= 3 else 1] != ans])

    def fig(c, x, y, w, h):
        for i, n in enumerate(shown):
            bx = x + i * 78 + (20 if i == 2 else 0); c.setStrokeColor(colors.lightgrey); c.rect(bx, y + 4, 62, 62); fit(c, n, bx, y + 4, 62, 62, .8)
        c.setFont('Helvetica-Bold', 20); c.setFillColor(colors.black); c.drawString(x + 64, y + 28, ':'); c.drawString(x + 64 + 98 - 6, y + 28, '::')
        c.drawString(x + 3 * 78 + 20 - 18, y + 28, ':'); qmark(c, x + 3 * 78 + 20, y + 4, 62, 62)
    return Q("Find the picture that completes the pair in the same way.", opts, a, f"{GOES[a1]}, and {GOES[a2][0].lower()}{GOES[a2][1:]}.", fig=fig, fig_h=72, od=od_pic, opt_h=70, opt_w=70)


def a_venn(rng, lv):
    p1, p2 = rng.sample(A('dog', 'cat', 'rabbit', 'fish', 'hamster', 'bird'), 2); x, y, z = rng.randint(2, 9), rng.randint(1, 6), rng.randint(2, 9)
    tot = x + y + z; ask = rng.choice(['both', 'first_total', 'only_second'] if lv > 1 else ['first_total', 'only_second'])
    show = {'x': x, 'y': y, 'z': z}
    if ask == 'both': show['y'] = '?'; ans = y; q = f"In a class of {tot} children, everyone likes at least one pet. How many children like BOTH pets?"
    elif ask == 'first_total': ans = x + y; q = f"How many children like the first pet (in the left circle) in all?"
    else: show['z'] = '?'; ans = z; q = f"In a class of {tot + 0} children, everyone likes at least one pet. How many like ONLY the second pet?"
    if ask == 'only_second': show = {'x': x, 'y': y, 'z': '?'}
    opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3), 0))

    def fig(c, ox, oy, w, h):
        c.setStrokeColor(colors.black); c.setLineWidth(1.5)
        c.saveState()
        c.setFillColor(colors.Color(.3, .5, 1, alpha=.18)); c.circle(ox + 90, oy + 60, 55, 1, 1)
        c.setFillColor(colors.Color(1, .5, .2, alpha=.18)); c.circle(ox + 160, oy + 60, 55, 1, 1)
        c.restoreState(); c.setStrokeColor(colors.black); c.setLineWidth(1.5); c.circle(ox + 90, oy + 60, 55, 1, 0); c.circle(ox + 160, oy + 60, 55, 1, 0)
        pic(c, p1, ox + 60, oy + 118, 26); pic(c, p2, ox + 190, oy + 118, 26)
        c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 20)
        c.drawCentredString(ox + 65, oy + 54, str(show['x'])); c.drawCentredString(ox + 125, oy + 54, str(show['y'])); c.drawCentredString(ox + 188, oy + 54, str(show['z'])); c.setLineWidth(1)
    return Q(q, [str(o) for o in opts], a, f"Left only {x}, both {y}, right only {z}. Answer: {ans}.", fig=fig, fig_h=135)


def a_arrange(rng, lv):
    if lv >= 2:  # four children; level 3 also shuffles the clues and words some from the other side
        p = rng.sample(NAMES, 4)
        cl = [f"{p[i + 1]} stands to the right of {p[i]}." if lv >= 3 and rng.random() < .5 else f"{p[i]} stands to the left of {p[i + 1]}." for i in range(3)]
        if lv >= 3: rng.shuffle(cl)
        idx, where = rng.choice([(0, 'at the left end'), (3, 'at the right end'), (1, 'second from the left')])
        opts, a = mc(rng, p[idx], [x for x in p if x != p[idx]])
        return Q(' '.join(cl) + f" Who is standing {where}?", opts, a, f"Left to right: {', '.join(p)}.")
    n = rng.sample(NAMES, 3); mode = rng.choice(['middle', 'first', 'last'])
    txt = f"{n[0]} stands to the left of {n[1]}. {n[2]} stands to the right of {n[1]}. Who is standing {'in the middle' if mode == 'middle' else 'at the left end' if mode == 'first' else 'at the right end'}?"
    ans = {'middle': n[1], 'first': n[0], 'last': n[2]}[mode]
    opts, a = mc(rng, ans, [x for x in n if x != ans] + [rng.choice([x for x in NAMES if x not in n])])
    return Q(txt, opts, a, f"Left to right: {n[0]}, {n[1]}, {n[2]}.")


# ---------------- NUMERICAL ----------------
def clock(c, cx, cy, r, hh, mm):
    c.setFillColor(colors.white); c.setStrokeColor(colors.black); c.setLineWidth(2); c.circle(cx, cy, r, 1, 1); c.setLineWidth(1)
    c.setFillColor(colors.black); c.setFont('Helvetica-Bold', r * .22)
    for i in range(1, 13):
        a = math.radians(90 - i * 30); c.drawCentredString(cx + r * .8 * math.cos(a), cy + r * .8 * math.sin(a) - r * .08, str(i))
    def hand(angle, ln, wd):
        a = math.radians(90 - angle); c.setLineWidth(wd); c.line(cx, cy, cx + ln * math.cos(a), cy + ln * math.sin(a))
    hand((hh % 12 + mm / 60) * 30, r * .5, 3.5); hand(mm * 6, r * .75, 2); c.setLineWidth(1); c.circle(cx, cy, 3, 1, 1)


def n_clock(rng, lv):
    mm = rng.choice([0, 30] if lv == 1 else [0, 15, 30, 45] if lv == 2 else list(range(0, 60, 5))); hh = rng.randint(1, 12)
    f = lambda h, m: f"{h}:{m:02d}"; ans = f(hh, mm)
    cand = [f(mm // 5 or 12, hh * 5 % 60), f(hh % 12 + 1, mm), f(hh, (mm + 30) % 60), f(hh % 12 + 1, (mm + 15) % 60), f((hh + 3) % 12 + 1, (mm + 45) % 60), f((hh - 2) % 12 + 1, (mm + 5) % 60)]
    cand = [x for x in dict.fromkeys(cand) if x != ans]; rng.shuffle(cand); opts, a = mc(rng, ans, cand)
    return Q("What time does the clock show?", opts, a, f"The short hand points to {hh} and the long hand to {mm // 5 or 12}: the time is {ans}.",
             fig=lambda c, x, y, w, h: clock(c, x + 66, y + 66, 60, hh, mm), fig_h=134)


def n_money(rng, lv):
    vals = [1, 2, 5] if lv == 1 else [1, 2, 5, 10] if lv == 2 else [2, 5, 10, 20, 50]
    coins = [rng.choice(vals) for _ in range(rng.randint(3, 4 + 2 * lv))]; tot = sum(coins)
    opts, a = mc(rng, tot, nums_near(rng, tot, (1, 2, 5, 10), 1))

    def fig(c, x, y, w, h):
        for i, v in enumerate(coins):
            cx, cy = x + 28 + (i % 8) * 54, y + h - 28 - (i // 8) * 54; gold = v in (1, 5, 20)
            c.setFillColor(colors.HexColor('#f9c846') if gold else colors.HexColor('#d0d4d9')); c.setStrokeColor(colors.HexColor('#8a6d12') if gold else colors.grey)
            c.circle(cx, cy, 22, 1, 1); c.setFillColor(colors.black); c.setFont('Helvetica-Bold', 15); c.drawCentredString(cx, cy - 5, str(v))
    return Q("How much money is there in all? (Each coin shows its value.)", [str(o) for o in opts], a, f"{' + '.join(map(str, coins))} = {tot}.", fig=fig, fig_h=60 + 54 * ((len(coins) - 1) // 8))


def n_more(rng, lv):
    a_, b_ = rng.sample(FRUIT + ANIM[:10], 2); hi = {1: 8, 2: 12, 3: 16}[lv]; x, y = rng.randint(3, hi), rng.randint(1, hi - 1)
    if x == y: y -= 1
    ans = abs(x - y); big = a_ if x > y else b_
    opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3), 1))

    def fig(c, ox, oy, w, h):
        for r_, (n, k) in enumerate([(x, a_), (y, b_)]):
            for i in range(n): pic(c, k, ox + 16 + (i % 12) * 24, oy + h - 16 - r_ * 34 - (i // 12) * 24, 22)
    return Q(f"How many more {pl(big)} than {pl(b_ if big == a_ else a_)} are there?", [str(o) for o in opts], a, f"Match them one to one. The ones left without a partner are the difference: {max(x, y)} - {min(x, y)} = {ans}.", fig=fig, fig_h=74 if max(x, y) <= 12 else 100)


def n_blocks(rng, lv):
    h_ = rng.randint(1, 3) if lv >= 3 else 0; t_, o_ = rng.randint(1, 9), rng.randint(1, 9); val = h_ * 100 + t_ * 10 + o_
    wr = pick3(rng, val, [x for x in [h_ * 100 + o_ * 10 + t_, val + 10, val - 10, val + 1, val - 1, val + 100, val - 100, val + 11, val - 9] if x > 0])
    opts, a = mc(rng, val, wr)

    def fig(c, x, y, w, h):
        cx = x + 10; c.setStrokeColor(colors.black)
        for _ in range(h_): c.setFillColor(colors.HexColor('#90caf9')); c.rect(cx, y + 8, 56, 56, 1, 1); cx += 66
        for _ in range(t_): c.setFillColor(colors.HexColor('#a5d6a7')); c.rect(cx, y + 8, 12, 70, 1, 1); cx += 18
        cx += 14
        for i in range(o_): c.setFillColor(colors.HexColor('#ffcc80')); c.rect(cx + (i % 5) * 16, y + 8 + (i // 5) * 16, 14, 14, 1, 1)
    return Q("What number is shown by the blocks?" + (" (big square = 100, long bar = 10, small cube = 1)" if h_ else " (long bar = 10, small cube = 1)"), [str(o) for o in opts], a, (f"{h_} big square{'s make' if h_ > 1 else ' makes'} {h_ * 100}, " if h_ else "") + f"{t_} long bar{'s make' if t_ > 1 else ' makes'} {t_ * 10} and {o_} small cube{'s make' if o_ > 1 else ' makes'} {o_}. Add them: {val}.", fig=fig, fig_h=88)


def n_story(rng, lv):
    k = rng.choice(FRUIT + COUNTABLE[:8]); nme = rng.sample(NAMES, 2); hi = {1: 9, 2: 14, 3: 20}[lv]; a_ = rng.randint(5, hi); b_ = rng.randint(2, min(a_ - 1, hi // 2 + 1))
    mode = rng.choice(['give', 'get'] if lv > 1 else ['give', 'get']); ans = a_ - b_ if mode == 'give' else a_ + b_
    txt = (f"{nme[0]} has {a_} {pl(k)}. {nme[0]} gives {b_} to {nme[1]}. How many {pl(k)} does {nme[0]} have left?" if mode == 'give'
           else f"{nme[0]} has {a_} {pl(k)}. {nme[1]} gives {nme[0]} {b_} more. How many {pl(k)} does {nme[0]} have now?")
    opts, a = mc(rng, ans, nums_near(rng, ans, (1, 2, 3, b_), 0))

    def fig(c, x, y, w, h):
        for i in range(a_): pic(c, k, x + 16 + (i % 10) * 26, y + h - 16 - (i // 10) * 26, 24)
    return Q(txt, [str(o) for o in opts], a, (f"Giving some away leaves fewer, so take away: {a_} - {b_} = {ans}." if mode == 'give' else f"Getting more makes more, so add: {a_} + {b_} = {ans}."), fig=fig, fig_h=30 + 26 * ((a_ - 1) // 10))


def n_order(rng, lv):
    hi = {1: 60, 2: 200, 3: 999}[lv]; ns = rng.sample(range(10, hi), 4); asc = rng.random() < .5
    srt = sorted(ns, reverse=not asc); f = lambda t: ', '.join(map(str, t))
    perms = [list(p) for p in itertools.permutations(ns) if list(p) != srt]; rng.shuffle(perms)
    opts, a = mc(rng, f(srt), [f(p) for p in perms[:6]])
    return Q(f"Arrange the numbers {f(ns)} from {'smallest to greatest' if asc else 'greatest to smallest'}.", opts, a, f"Compare tens (and hundreds) first: {f(srt)}.")


LABEL = {'v_hidden': 'Hidden animal', 'v_dots': 'Dot-to-dot letter', 'v_cut': 'Paper cut', 'v_fold': 'Paper fold & punch', 'v_count_pics': 'Count the pictures',
         'v_mirror_pic': 'Mirror picture', 'v_shadow': 'Shadow match', 'v_path': 'Robot path', 'v_odd_pic': 'Odd one out (pictures)', 'v_tile': 'Pattern tile',
         'a_pic_seq': 'Picture pattern', 'a_picture_sum': 'Picture sums', 'a_balance': 'Balance puzzle', 'a_analogy_pic': 'Picture pairs', 'a_venn': 'Venn diagram',
         'a_arrange': 'Who stands where', 'n_clock': 'Clock', 'n_money': 'Money', 'n_more': 'How many more', 'n_blocks': 'Place-value blocks', 'n_story': 'Story sums', 'n_order': 'Ordering numbers'}
