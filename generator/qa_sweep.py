"""Generator health check. Run: python3.12 qa_sweep.py   (about a minute)

Builds every skill x level x 60 sheets and fails (exit 1) on: a sheet that raises, a question
that fell back to another kind, duplicate options, a missing explanation.
Repeat rate is only a warning. oracles.py then re-solves every number/logic/time/series question
from its text alone and fails if the keyed answer differs.
shortcut: picture, memory and word-bank questions are not re-solved (picture makers were checked by eye, one sample each); add an oracle per kind as they are found."""
import sys, re, collections
import make_sheets as M, types2, types3, types4, types5, oracles

SKILLS = ['Numerical Ability', 'Analytical Thinking', 'Visual', 'Verbal', 'Memory & Concentration', 'Mixed', 'Feelings & Friends']
label = lambda f: next((m.LABEL[f.__name__] for m in (types2, types3, types4, types5) if f.__name__ in m.LABEL), f.__name__.split('_', 1)[1].replace('_', ' ').title())

checked = collections.Counter()

fails, warns, total, seen = [], [], 0, collections.defaultdict(list)
for sk in SKILLS:
    for lv in range(0, 4 if sk == 'Feelings & Friends' else 6):
        for num in range(1, 61):
            try: fs, _, _ = M.plan(sk, num, lv); qs = M.build(sk, num, lv)
            except Exception as e: fails.append(f'{sk} L{lv} #{num}: {type(e).__name__} {str(e)[:60]}'); continue
            for f, q in zip(fs, qs):
                total += 1; o = [str(x) for x in q.opts]
                if q.kind != label(f): fails.append(f'{sk} L{lv} #{num}: {f.__name__} became {q.kind}')
                if len(set(o)) != 4: fails.append(f'{sk} L{lv} #{num}: duplicate options in {f.__name__}')
                name, ok = oracles.check(q); checked[name] += 1
                if ok is False: fails.append(f'{sk} L{lv} #{num}: {f.__name__} answer fails the {name} check: {q.text[:60]!r}')
                if not q.why: fails.append(f'{sk} L{lv} #{num}: no explanation in {f.__name__}')
                seen[(sk, lv)].append((q.text, tuple(o)))
for k, v in sorted(seen.items()):
    if len(set(v)) < .85 * len(v): warns.append(f'{k[0]} L{k[1]}: only {len(set(v))} of {len(v)} questions are different')
print(f'{total} questions built; {total - checked[None]} answers re-solved independently ({len(checked) - 1} kinds); {checked[None]} not re-solvable from text (pictures, memory, word banks)')
for w in warns: print('warning:', w)
for x in fails[:20]: print('FAIL:', x)
print(f'{len(fails)} failures, {len(warns)} warnings'); sys.exit(bool(fails))
