"""Writes site/demo.json: text-only sample questions for the public 3-question demo.
Run from the logiqids folder: python3.12 site/build_demo.py
Skips pictures, timed memory and Feelings & Friends (those need a parent or a screen timer).
shortcut: fixed sheets 1-40, so the demo set is stable; widen the range for more variety."""
import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'generator'))
import make_sheets as M

WORLDS = {'Numerical Ability': 'Number Galaxy', 'Analytical Thinking': 'Detective Island', 'Verbal': 'Word Castle'}
out, seen = [], set()
for sk, world in WORLDS.items():
    for lv in (1, 2, 3):
        got = 0
        for num in range(1, 41):
            for q in M.build(sk, num, lv):
                key = (q.text, tuple(map(str, q.opts)))
                if q.fig or q.od or key in seen or '\n\n' in q.text or len(q.text) > 160: continue
                seen.add(key); got += 1
                out.append({'world': world, 'level': lv, 'kind': q.kind, 'text': q.text, 'opts': [str(o) for o in q.opts], 'ans': q.ans, 'why': q.why})
                if got == 12: break
            if got == 12: break
# Ages 4-5 (Level 0) are mostly pictures: draw each picture once to site/img/ with the app's own drawing code.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'practice'))
import server, base64, hashlib
IMG = os.path.join(os.path.dirname(__file__), 'img'); os.makedirs(IMG, exist_ok=True)
for sk, world in {**WORLDS, 'Visual': 'Picture Park'}.items():
    if sk == 'Analytical Thinking': continue  # its level 0 questions need picture options, which the demo cannot show
    got = 0
    for num in range(1, 41):
        for q in M.build(sk, num, 0):
            key = (q.text, tuple(map(str, q.opts)))
            if q.od or key in seen or '\n\n' in q.text or len(q.text) > 160: continue
            e = {'world': world, 'level': 0, 'kind': q.kind, 'text': q.text, 'opts': [str(o) for o in q.opts], 'ans': q.ans, 'why': q.why}
            if q.fig:
                d = server.png(lambda c, q=q: q.fig(c, 0, 0, 515, q.fig_h), 515, q.fig_h)
                name = hashlib.md5(d.encode()).hexdigest()[:10] + '.png'
                open(os.path.join(IMG, name), 'wb').write(base64.b64decode(d.split(',', 1)[1])); e['img'] = 'img/' + name
            seen.add(key); got += 1; out.append(e)
            if got == 12: break
        if got == 12: break
json.dump(out, open(os.path.join(os.path.dirname(__file__), 'demo.json'), 'w'), ensure_ascii=False, indent=0)
print(len(out), 'questions')
for w in [*WORLDS.values(), 'Picture Park']: print(w, [sum(1 for x in out if x['world'] == w and x['level'] == l) for l in (0, 1, 2, 3)])
