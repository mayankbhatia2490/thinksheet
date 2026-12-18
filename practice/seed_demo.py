# Builds a throwaway demo database (never the live one): 3 demo kids with ten days of made-up answers.
import os, sys, random, time
DBP = sys.argv[1]; os.environ['DB'] = DBP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import server as S
rng = random.Random(7)
for n, a in [('Mia', 4), ('Dev', 7), ('Zara', 9)]: S.add_kid(n, a, '1234')
plan = {'Mia': (4, [0], ['Numerical Ability', 'Visual', 'Verbal', 'Memory & Concentration', 'Mixed'], .8),
        'Dev': (7, [1, 2], ['Numerical Ability', 'Analytical Thinking', 'Verbal', 'Visual', 'Memory & Concentration', 'Feelings & Friends'], .65),
        'Zara': (9, [3, 4], ['Numerical Ability', 'Analytical Thinking', 'Verbal', 'Visual', 'Mixed'], .55)}
c = S.db(); now = time.time(); rows = 0
for kid, (age, lvls, skills, p) in plan.items():
    for si, sk in enumerate(skills):
        for lv in lvls:
            if not S.allowed(kid, age, sk, lv): continue
            for num in (1, 2, 3):
                day = rng.randint(0, 9); sid = f'{kid}-{sk}-{lv}-{num}'
                try: qs = S.get_sheet(sk, num, lv)[0]
                except Exception as e: print('skip', sk, lv, num, e); continue
                for qi, q in enumerate(qs):
                    ok = int(rng.random() < p - 0.05 * lv)
                    ch = q.ans if ok else (q.ans + 1) % max(len(q.opts), 2)
                    c.execute('insert into attempts(ts,sid,skill,level,num,qi,kind,choice,correct,ms,typed,kid,mode,sig) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                              (now - day * 86400 + qi * 20, sid, sk, lv, num, qi, q.kind, ch, ok, rng.randint(4000, 40000), None, kid, 'test' if num == 3 else None, S.sig(q))); rows += 1
c.commit(); print(rows, 'attempts;', 'family code:', S.family_code())
