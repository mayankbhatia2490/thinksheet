"""Check logins, age levels and per-child XP on a throwaway database: python3.12 practice/test_server.py"""
import json, os, re, sqlite3, tempfile, threading, time, urllib.request
from http.server import ThreadingHTTPServer

tmp = tempfile.mkdtemp()
os.environ['DB'] = os.path.join(tmp, 't.db')
c = sqlite3.connect(os.environ['DB'])  # a database from before logins: its rows must stay with Viaansh
c.execute('create table attempts(ts real, sid text, skill text, level int, num int, qi int, kind text, choice int, correct int, ms int)')
c.execute("insert into attempts values(1,'old','Visual',1,1,0,'x',0,1,5000)"); c.commit(); c.close()
import server

srv = ThreadingHTTPServer(('127.0.0.1', 0), server.H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}'


def call(path, body=None, cookie='', host=None, fwd=None):
    req = urllib.request.Request(BASE + path, data=None if body is None else json.dumps(body).encode(), headers={'Cookie': cookie})
    if host: req.add_header('Host', host)
    if fwd: req.add_header('X-Forwarded-For', fwd)
    try:
        with urllib.request.urlopen(req) as r: return r.status, json.load(r), (r.headers.get('Set-Cookie') or '').split(';')[0]
    except urllib.error.HTTPError as e: return e.code, json.load(e), ''


assert call('/api/progress')[0] == 401
assert call('/api/kids', {'name': 'X', 'age': 9, 'pin': '1111'}, host='192.168.1.5:8000')[0] == 401, 'another device without the family code'
assert call('/api/kids', {'name': 'X', 'age': 9, 'pin': '1111'}, fwd='203.0.113.5')[0] == 401, 'a tunnel visitor without the family code'
assert call('/api/kids', {'name': 'viaansh', 'age': 7, 'pin': '1111'})[0] == 200
assert call('/api/kids', {'name': 'Older', 'age': 9, 'pin': '2222'})[0] == 200
assert call('/api/login', {'name': 'Older', 'pin': '0000'})[0] == 400
young = call('/api/login', {'name': 'viaansh', 'pin': '1111'})[2]
old = call('/api/login', {'name': 'Older', 'pin': '2222'})[2]
p1, p2 = call('/api/progress', cookie=young)[1], call('/api/progress', cookie=old)[1]
assert p1['levels'] == [1, 2, 3] and p2['levels'] == [3, 4, 5]
assert p1['answered'] == 1 and p2['answered'] == 0, 'old history belongs to Viaansh only'
assert call('/api/sheet?skill=Visual&num=1&level=5', cookie=young)[0] == 400
assert call('/api/sheet?skill=Visual&num=1&level=1', cookie=old)[0] == 400
assert call('/api/sheet?skill=Visual&num=1&level=3', cookie=old)[0] == 200
ans = {'skill': 'Visual', 'level': 3, 'num': 1, 'qi': 0, 'sid': 's1', 'choice': 0, 'mode': 'test', 'ms': 3000}
assert call('/api/answer', ans, cookie=old)[0] == 200
p1b, p2b = call('/api/progress', cookie=young)[1], call('/api/progress', cookie=old)[1]
assert p2b['xp'] > 0 and p2b['answered'] == 1 and p1b['xp'] == p1['xp'], 'XP is per child'
for _ in range(5): call('/api/login', {'name': 'Older', 'pin': '0000'})
assert 'Wait' in call('/api/login', {'name': 'Older', 'pin': '2222'})[1]['error']
# a visitor over the public link: nothing without the family code
pub = dict(host='x.ts.net', fwd='203.0.113.5')
assert call('/api/kids', **pub)[1] == {'locked': True}
assert call('/api/login', {'name': 'viaansh', 'pin': '1111'}, **pub)[0] == 401
assert call('/api/board', cookie=young, **pub)[0] == 401, 'a session alone is not enough'
assert call('/api/family', {'code': 'WRONGCODE1'}, **pub)[0] == 400
code = call('/api/kids')[1]['code']
fam = call('/api/family', {'code': code.lower()}, **pub)[2]
assert fam.startswith('fam=')
seen = call('/api/kids', cookie=fam, **pub)[1]
assert seen['code'] is None and not seen['parent'] and len(seen['kids']) == 2
# three wrong family codes lock entry for a minute, but not a device that is already in
for _ in range(3): assert 'not right' in call('/api/family', {'code': 'WRONGCODE1'}, **pub)[1]['error']
assert 'Wait' in call('/api/family', {'code': code}, **pub)[1]['error']
assert len(call('/api/kids', cookie=fam, **pub)[1]['kids']) == 2
server.fails[None] = (0, 0)
assert call('/api/family', {'code': code}, **pub)[2] == fam
sid = call('/api/login', {'name': 'viaansh', 'pin': '1111'}, cookie=fam, **pub)[2]
players = call('/api/board', cookie=fam + '; ' + sid, **pub)[1]['players']
assert {p['name'] for p in players} == {'viaansh', 'Older'}
assert players == sorted(players, key=lambda p: (-p['week']['right'], -p['xp']))
assert call('/api/kids', {'name': 'X', 'age': 9, 'pin': '1111'}, cookie=fam, **pub)[0] == 403, 'the family code does not make a visitor the parent'
# only the first answer to a question counts: putting it right later, or repeating it, adds nothing
first = call('/api/answer', dict(ans, sid='r0', level=1, num=5, choice=0), cookie=young)[1]
assert first['first'] and first['xp'] > 0
w1 = call('/api/progress', cookie=young)[1]
for i in range(4):
    again = call('/api/answer', dict(ans, sid='r%d' % i, level=1, num=5, choice=i), cookie=young)[1]
    assert again['xp'] == 0 and not again['first']
w2 = call('/api/progress', cookie=young)[1]
assert w2['xp'] == w1['xp'] and w2['week']['right'] == w1['week']['right'] == int(first['correct']) and w2['week']['answered'] == w1['week']['answered'] + 4
for q in range(10): call('/api/answer', dict(ans, sid='full', level=1, num=2, qi=q), cookie=young)
p = call('/api/progress', cookie=young)[1]
assert p['stars']['Visual|1|2'] in (1, 2, 3) and 'Visual|1|1' not in p['stars'], 'stars only for finished sheets'
assert p['today'] == p['week']['right'], 'old history does not count towards today'
assert all(set(p) == {'name', 'week', 'badges', 'xp', 'rank', 'streak', 'sheets'} for p in players)
# one question answered ten times is not a finished sheet
for _ in range(10): call('/api/answer', dict(ans, sid='farm', level=2, num=7, qi=0), cookie=young)
p = call('/api/progress', cookie=young)[1]
assert 'Visual|2|7' not in p['stars'] and p['sheets'] == 1
# question numbers that do not exist are refused
for bad in ({'qi': -1}, {'qi': 10}, {'num': 0}, {'num': 10 ** 12}):
    assert call('/api/answer', dict(ans, level=1, **bad), cookie=young)[0] == 400, bad
# a second go at a finished sheet can add stars, never points; the level table keeps the first answers
key = server.get_sheet('Visual', 3, 1)[0]
for q in range(10): call('/api/answer', dict(ans, sid='go1', level=1, num=3, qi=q, choice=(key[q].ans + 1) % 4, text=None), cookie=young)
before = call('/api/progress', cookie=young)[1]
for q in range(10): call('/api/answer', dict(ans, sid='go2', level=1, num=3, qi=q, choice=key[q].ans), cookie=young)
after = call('/api/progress', cookie=young)[1]
assert before['stars']['Visual|1|3'] == 1 and after['stars']['Visual|1|3'] == 3
assert after['xp'] == before['xp'] and after['sheets'] == before['sheets'] and after['grid'] == before['grid']
g = next(x for x in after['grid'] if x['skill'] == 'Visual' and x['level'] == 1)
assert g['sheets'] == 2 and g['n'] == 22 and g['right'] <= 12 and g['secs'] >= 3, g
assert call('/api/sheet?skill=Visual&num=1&level=1', cookie=young)[1]['limit'] == server.LIMIT[1]
call('/api/logout', {}, cookie=old)
assert call('/api/progress', cookie=old)[0] == 401
# speed earns nothing: points come from being right, typing it in, and having a go
assert server.xp_for(1, True) == 10 and server.xp_for(3, True) == 20 and server.xp_for(3, True, True) == 30 and server.xp_for(1, False) == 2
assert call('/api/answer', dict(ans, sid='q1', level=1, num=4, qi=0, choice=server.get_sheet('Visual', 4, 1)[0][0].ans, ms=500), cookie=young)[1]['xp'] == 10, 'a fast right answer is worth the same'
# profile: each child sees their own, only the laptop sees them side by side
s = call('/api/login', {'name': 'viaansh', 'pin': '1111'})[2]
code_, mine, _ = call('/api/profile', cookie=s)
assert code_ == 200 and mine['name'].lower() == 'viaansh' and mine['verdict'] == 'Too early to tell', mine
assert call('/api/profile')[0] == 401
assert [k['age'] for k in call('/api/family-report')[1]] == [7, 9]
assert call('/api/family-report', cookie=fam, **pub)[0] == 403, 'the family code must not show all children'
kid = server.profile('viaansh')[0]
c = server.db()
for i in range(40):  # 40 different questions, every fourth one a quick wrong tap
    c.execute('insert into attempts(ts,sid,skill,level,num,qi,kind,choice,correct,ms,kid) values(?,?,?,?,?,?,?,?,?,?,?)',
              (2e9 + i, 'g', 'Verbal', 1, 9, i, 'x', 0, int(i % 4 > 0), 1500 if i % 4 == 0 else 8000, kid))
c.commit(); c.close()
A = server.analysis(kid, 7); verbal = next(x for x in A['skills'] if x['skill'] == 'Verbal')
assert len(A['weeks']) == 4 and all({'start', 'days', 'sheets', 'answers', 'pct'} <= set(w) for w in A['weeks']) and A['last'] and A['fix'] >= 0, A['weeks']  # parent dashboard rows
assert A['verdict'] == 'Read with care' and verbal['guesses'] == 5 and verbal['verdict'].startswith('Guessing'), A
# data is copied once a day
copies = os.listdir(os.path.join(tmp, 'backups'))
assert len(copies) == 1 and copies[0].endswith('.db'), copies
c = sqlite3.connect(os.path.join(tmp, 'backups', copies[0])); assert c.execute('select count(*) from attempts').fetchone()[0] > 0; c.close()
# wrong PINs sent all at once still stop at five
server.add_kid('Rush', 8, '4444')
said = []
def guess():
    try: server.login('Rush', '0000')
    except ValueError as e: said.append(str(e))
many = [threading.Thread(target=guess) for _ in range(20)]
for t in many: t.start()
for t in many: t.join()
assert sum(m == 'Wrong PIN.' for m in said) == 5 and len(said) == 20, said
# a changed PIN replaces the old one (made-up PINs, temporary database)
import set_pin
set_pin.set_pin('viaansh', '4321')
assert 'error' in call('/api/login', {'name': 'viaansh', 'pin': '1111'})[1]
assert call('/api/login', {'name': 'viaansh', 'pin': '4321'})[0] == 200
for who, bad in (('viaansh', '12'), ('nobody', '4321')):
    try: set_pin.set_pin(who, bad); raise SystemExit('bad PIN change was accepted')
    except ValueError: pass
# fix-it round: a miss comes back from the next day, earns no points twice, and leaves once it is put right
qs = server.get_sheet('Verbal', 1, 3)[0]
def miss(qi, ts, kind=None):
    c = sqlite3.connect(os.environ['DB'])
    c.execute("insert into attempts(ts,sid,skill,level,num,qi,kind,choice,correct,ms,kid) values(?,'m','Verbal',3,1,?,?,?,0,9000,'Older')",
              (ts, qi, kind or qs[qi].kind, (qs[qi].ans + 1) % len(qs[qi].opts))); c.commit(); c.close()
server.sessions.clear(); server.fails.clear()
old = call('/api/login', {'name': 'Older', 'pin': '2222'})[2]
call('/api/answer', {**ans, 'mode': 'practice', 'choice': (server.get_sheet('Visual', 1, 3)[0][0].ans)}, cookie=old)  # settles the earlier Visual answer
assert call('/api/progress', cookie=old)[1]['fix'] == 0
miss(0, time.time() - 2 * 86400); miss(1, time.time()); miss(2, time.time() - 2 * 86400, 'another kind')
due = call('/api/fixit', cookie=old)[1]['questions']
assert [(q['skill'], q['num'], q['qi']) for q in due] == [('Verbal', 1, 0)], 'not today\'s miss, not a changed question'
assert call('/api/progress', cookie=old)[1]['fix'] == 1
# it comes back as a new question of the same kind, not the letter the child may remember
v1 = server.get_variant('Verbal', 1, 3, 0, 1)[0]
assert due[0]['v'] == 1 and due[0]['sig'] == server.sig(v1) and server.sig(v1) != server.sig(qs[0]) and v1.kind == qs[0].kind
assert server.sig(server.get_variant('Verbal', 1, 3, 0, 2)[0]) != server.sig(v1), 'every try gets new numbers'
xp = call('/api/progress', cookie=old)[1]['xp']
stale = call('/api/answer', {'skill': 'Verbal', 'level': 3, 'num': 1, 'qi': 0, 'sid': 'f1', 'choice': 0, 'sig': server.sig(qs[0]), 'v': 1}, cookie=old)
assert stale[0] == 409, 'the old question is not the one that was asked'
wrong = call('/api/answer', {'skill': 'Verbal', 'level': 3, 'num': 1, 'qi': 0, 'sid': 'f1', 'choice': (v1.ans + 1) % 4, 'sig': due[0]['sig'], 'v': 1}, cookie=old)[1]
assert not wrong['correct'] and not wrong['first']
assert call('/api/fixit', cookie=old)[1]['questions'] == [], 'a wrong try waits until tomorrow'
c = sqlite3.connect(os.environ['DB']); c.execute("update attempts set ts=ts-172800 where sid='f1'"); c.commit(); c.close()
again = call('/api/fixit', cookie=old)[1]['questions']
assert len(again) == 1 and again[0]['v'] == 2 and again[0]['sig'] != due[0]['sig'], 'a wrong try stays in the list, with a new question'
got = call('/api/answer', {'skill': 'Verbal', 'level': 3, 'num': 1, 'qi': 0, 'sid': 'f2', 'choice': server.get_variant('Verbal', 1, 3, 0, 2)[0].ans, 'sig': again[0]['sig'], 'v': 2, 'ms': 9000}, cookie=old)[1]
assert got['correct'] and not got['first'] and got['xp'] == 0
after = call('/api/progress', cookie=old)[1]
assert after['fix'] == 0 and after['xp'] == xp, 'right on a new question retires it and adds no points'
assert call('/api/answer', {'skill': 'Verbal', 'level': 3, 'num': 1, 'qi': 0, 'sid': 'f3', 'choice': 0, 'v': 5000}, cookie=old)[0] == 400
# a saved answer is only matched to the question it was about, even when the generator has since changed the slot
q = server.get_sheet('Visual', 1, 3)[0][0]
row = lambda sk, lv, sg: (0, 's', sk, lv, 1, 0, q.kind, 0, 0, 0, None, None, sg)
assert server.same_question(row('Visual', 3, server.sig(q)), q) and not server.same_question(row('Visual', 3, 'changed'), q)
assert server.same_question(row('Visual', 1, None), q) and server.same_question(row('Verbal', 3, None), q)
assert not server.same_question(row('Visual', 3, None), q), 'older answers at a level that was made harder'
srv.shutdown()
# journey levels: two strong first tries go up, repeats do not count, two weak go down, never below the age's start
sheet = lambda ts, lv, num, right: {'ts': ts, 'skill': 'Visual', 'level': lv, 'num': num, 'right': right, 'total': 10}
at = lambda sheets, age=6: next(x for x in server.skill_levels(sheets, age) if x['skill'] == 'Visual')
assert at([])['level'] == 1 and at([], 9)['level'] == 3
assert at([sheet(1, 1, 1, 8), sheet(2, 1, 2, 9)])['level'] == 2
assert at([sheet(1, 1, 1, 9), sheet(2, 1, 1, 10)])['level'] == 1, 'the same sheet again does not count'
down = at([sheet(1, 1, 1, 8), sheet(2, 1, 2, 8), sheet(3, 2, 1, 3), sheet(4, 2, 2, 4)])
assert down['level'] == 1 and down['peak'] == 2
assert at([sheet(1, 3, 1, 2), sheet(2, 3, 2, 2)], 9)['level'] == 3
climb = [sheet(t, lv, t, 10) for t, lv in enumerate([1, 1, 2, 2, 3, 3, 4, 4])]
assert at(climb)['level'] == 5, 'a young child who keeps passing keeps moving forward'
# an earned level opens on the server, an unearned one stays shut
server.add_kid('Climber', 6, '3333')
assert not server.allowed('Climber', 6, 'Visual', 4)
c = server.db()
for n, lv in enumerate([3, 3], 1):
    for q in range(10): c.execute("insert into attempts(ts,sid,skill,level,num,qi,kind,choice,correct,ms,kid) values(?,?,'Visual',?,?,?,'x',0,1,5000,'Climber')", (n, f'c{n}', lv, n, q))
c.commit(); c.close()
assert server.allowed('Climber', 6, 'Visual', 4) and not server.allowed('Climber', 6, 'Verbal', 4) and not server.allowed('Climber', 6, 'Visual', 5)
p = server.progress('Climber', 6)
assert p['stop'] == 3 and p['queue'][0] == 'Numerical Ability' and p['queue'][-1] == 'Visual' and p['path'] == [3, 3]
# Verbal and Memory & Concentration: every level builds, four different options, memory items hide what they show
for skill in ('Verbal', 'Memory & Concentration'):
    for lv in range(1, 6):
        for n in range(1, 101):
            for q in server.ms.build(skill, n, lv):
                opts = [str(o) for o in q.opts]
                assert len(set(opts)) == 4 and 0 <= q.ans < 4, (skill, lv, n, q.text, opts)
                if q.kind.startswith('Remember'): assert q.flash and q.secs >= 2 and q.flash not in q.text, (q.kind, q.text)
assert any(x['flash'] for x in server.get_sheet('Memory & Concentration', 1, 1)[1])
# levels 4 and 5: different options and a real answer; the marble story's answer is worked out again from its words
marbles = 0
for skill in ('Numerical Ability', 'Analytical Thinking', 'Visual', 'Mixed'):
    for lv in (4, 5):
        for n in range(1, 101):
            for q in server.ms.build(skill, n, lv):
                opts = [str(o) for o in q.opts]
                assert len(set(opts)) == len(opts) and 0 <= q.ans < len(opts), (skill, lv, n, q.text, opts)
                m = re.search(r'has (\d+) marbles and shares them equally into (\d+) bags\. \w+ takes (\d+) bags and gets (\d+) more marbles', q.text)
                if m:
                    total, bags, taken, more = map(int, m.groups()); marbles += 1
                    assert total % bags == 0 and taken <= bags and int(opts[q.ans]) == taken * total // bags + more, (q.text, opts, q.ans)
assert marbles > 20, marbles
# parent quiz: a first guess, never lower than the age's start, one level up at most, none for a child who cannot read
top = {'reading': 3, 'counting': 3, 'patterns': 2, 'memory': 3, 'focus': 3}
low = {k: 0 for k in top}
assert set(server.placement(8, low).values()) == {3}, 'lowest answers stay at the age start'
up = server.placement(8, top)
assert up['Verbal'] == up['Visual'] == 4 and up['Feelings & Friends'] == 3, up  # at most one level up; Feelings & Friends tops out at 3
assert max(server.placement(6, top).values()) == 2 and max(server.placement(5, top).values()) == 0, 'ages 4-5 are never lifted'
assert server.placement(8, {**top, 'reading': 0})['Verbal'] == 3 and server.placement(8, {**top, 'focus': 0})['Visual'] == 3
try: server.placement(8, {**top, 'reading': 9}); raise SystemExit('bad answer accepted')
except ValueError: pass
server.add_kid('Quizzed', 8, '4444'); server.save_placement('Quizzed', 8, top)
assert server.starts_of('Quizzed')['Verbal'] == 4 and server.starts_of('Quizzed').get('Feelings & Friends') is None
assert next(x for x in server.progress('Quizzed', 8)['skills'] if x['skill'] == 'Verbal')['level'] == 4
assert server.allowed('Quizzed', 8, 'Verbal', 4), 'a quiz start opens its level'
server.save_placement('Quizzed', 8, low); assert server.starts_of('Quizzed') == {}, 'saving again replaces the earlier answers'
# Verbal level 1: sheets 1-2 (already answered) are unchanged, and no question repeats across the 60 sheets
import make_sheets as ms
seen = {(q.text, tuple(map(str, q.opts))) for n in range(1, 61) for q in ms.build('Verbal', n, 1)}
assert len(seen) == 600, len(seen)
fs, rng, lv = ms.plan('Verbal', 2, 1)
assert [q.text for q in ms.build('Verbal', 2, 1)] == [ms.make(f, rng, lv).text for f in fs], 'sheet 2 must stay as the children saw it'

# Level 0 (ages 4-5): only for the little ones, short, no repeats on a sheet, Fix-it variants work, older children are unchanged
assert server.levels(4) == [0, 1, 2, 3] and server.levels(5) == [0, 1, 2, 3] and server.levels(6) == [1, 2, 3] and server.levels(9) == [3, 4, 5]
server.add_kid('Tiny', 4, '4444'); server.add_kid('Bigger', 9, '4444')
assert all(x['level'] == 0 for x in server.progress('Tiny', 4)['skills'])
assert server.allowed('Tiny', 4, 'Visual', 0) and not server.allowed('Bigger', 9, 'Visual', 0) and not server.allowed('Viaansh', 6, 'Visual', 0)
for sk in ['Numerical Ability', 'Analytical Thinking', 'Visual', 'Memory & Concentration', 'Verbal', 'Feelings & Friends', 'Mixed']:
    for n in (1, 2, 30):
        qs = ms.build(sk, n, 0)
        assert len(qs) == 10 and len({ms._key(q) for q in qs}) == 10, (sk, n)
        assert max(len(q.text.split()) for q in qs) <= (23 if sk == 'Feelings & Friends' else 12), (sk, n)
    assert ms.variant(sk, 1, 0, 3, 1).opts
print('level 0 checks passed')
c.close()
print('all checks passed')
