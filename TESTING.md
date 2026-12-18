# How to test ThinkSheet on the laptop (never touches the live NAS data)

## 1. Are all puzzles built correctly?
From the `generator` folder: `python3.12 qa_sweep.py` (about 2 minutes).
It builds every skill x level x sheet (24000 questions) and checks: one right answer, no repeated options, readable length.
For 4119 questions it also re-solves the answer with a second program (`oracles.py`). The other ~19900 (pictures, memory, word banks) get the other checks only.
Last run 2026-12-18: 0 failures, 2 warnings (Feelings and Verbal at Level 0 repeat some questions across sheets).

From the `practice` folder: `python3.12 test_server.py` checks levels, scoring, logins, Fix-it, the parent quiz and Level 0. Expect "all checks passed".

## 2. See it as a parent (demo copy with made-up children)
From the `practice` folder:
    python3.12 seed_demo.py demo.db
    $env:DB="demo.db"; $env:PORT="8890"; python3.12 server.py
Open http://localhost:8890. Demo children Mia (4), Dev (7), Zara (9), PIN 1234 (demo only).
- Players page, Log in as Dev: home map of stops, leaderboard, level grid.
- My profile: weekly table, skill radar, what each skill means, question types weakest first.
- Review: questions to look at again, with the reason.
- Log out, then "Family report": compare the children.
- "Parent quiz": set a child's starting level.
Delete demo.db when done. Never point DB at the live progress.db.

## 3. Not covered by any test
A real child using it; a real phone voice for Read to me; the picture puzzles for ages 4 to 5.
