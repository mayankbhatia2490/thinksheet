# Logiqids worksheets

The rules behind levels, points and questions, with sources: [LOGIC.md](LOGIC.md).

- `pdfs/` - the 133 original sheets downloaded from the history page (Analytical 58, Visual 48, Numerical 27). History list is in `history.json`; extracted text in `corpus.json`.
- `generator/make_sheets.py` - makes new sheets in the same format (10 MCQs, A4, a-d in 2 columns, picture questions) plus a separate `_answers.pdf` with explanations.
- `new_sheets/` - starter pack: levels 1-3, sheets 1-3, each skill + Mixed.

## Make more

Use the Python 3.12 that has reportlab (plain `python` here is 3.14 without it):

    python3.12 generator/make_sheets.py --skill all --start 4 --count 10 --level 2 --out new_sheets
    python3.12 generator/make_sheets.py --skill mixed --start 1 --count 5 --level 3 --out new_sheets
    python3.12 generator/make_sheets.py --selftest

`--skill` numerical | analytical | visual | mixed | all. Same sheet number + level always gives the same sheet, so new numbers give new sheets.
Levels: 1 = first-grade numbers, 2 = like the originals, 3 = bigger numbers, 3-digit abacus, rotations/mixed patterns.

## Online practice (for Viaansh)

Double-click `practice/start.bat` (or run `python3.12 practice/server.py`). It opens http://localhost:8000.
- **Children and logins:** open http://localhost:8000 on the laptop and add each child (name, age, 4-digit PIN). Adding is only possible on the laptop. Ages up to 7 get levels 1-3, ages 8 and up get levels 3-5. XP, grades and Review are kept per child. Earlier answers belong to the name `Viaansh`.
- **Public link:** https://stellarcloud.taile4c1ef.ts.net:8443/ (Tailscale Funnel on the NAS). A new device asks for the family code once; three wrong codes lock code entry for a minute, for every new device. Turn the link off on the NAS with `sudo tailscale funnel --https=8443 off`.
- **Fun parts:** star map of sheets (1 star for finishing, 2 for 7+, 3 for 10/10), daily goal of 10 right, cheers for right answers, Players board and badges that every logged-in child sees.
- **Practice or Test:** Test shows no right/wrong until the end.
- **My journey** (home page): one Play button. The app picks the skill (the one not played for longest) and the level. A child answers one question at a time and sees right/wrong with the reason. Every 5th stop is a checkpoint with answers at the end.
- **How levels move:** two first tries of 8+/10 in a row take that skill up a level (also past the age's usual top, up to 5; Feelings 3), two of 4 or less take it down, never below the age's starting level. Only the first answer to each question counts. Worked out from the saved answers; see `skill_levels` in `server.py`. Choosing skill and level by hand is still there under "Free practice".
- Every answer is saved in `practice/progress.db`; the **My profile** page shows sheets done, accuracy, streak, an analysis profile with a radar chart (each skill against an 80% target) and the weakest question types.
- **Analysis profile:** says first how far to trust the results (too early under 30 questions; "read with care" if 15% or more of the last 60 answers were wrong taps under 4 seconds), then for each skill the level, share right, seconds per question, quick wrong taps, last sheet scores and what it means. It uses the last 20 first tries per skill and shows no percentage under 10.
- **Family report** (laptop only): log out on http://localhost:8000, then press the button on the sign-in page to see all children side by side. The public link cannot open it.
- **Daily backup:** one copy a day of the answers in `practice/backups/`, made when the server starts or an answer is saved.
- XP and grades: right answer = 10 XP (+5 per level above 1), wrong = 2 XP; a finished sheet gives +20 XP at 7/10 or better, +50 for 10/10. Sheet grade: A+ 10/10, A 9, B 8, C 7, D below. Ranks: Rookie 0, Explorer 200, Thinker 600, Puzzle Pro 1500, Brain Master 3000, Genius 6000 XP (edit `RANKS` in `server.py`). Only the first answer to a question earns XP, grades, accuracy and level moves; trying a sheet again can only improve its stars. All worked out from the saved answers, so earlier practice already counts.
- **Question clock:** the time allowed (Level 1: 30s, 2: 40s, 3: 60s, 4: 75s, 5: 90s; edit `LIMIT` in `server.py`) is a nudge only: being quick earns no points. When the clock ends nothing is lost. It starts after "Think first" or after the hidden picture, and the sheet's total time is shown at the end.
- **My levels** (home and My progress): for each skill and level, the share right on the first try, how many questions, where the child is now and, on My progress, the average time per question.
- **Levels 4 (Challenge) and 5 (Genius)** use the multi-step types in `generator/types3.py` (two-step stories, secret codes, who-is-lying, magic squares, turn-then-flip, symmetry, cube towers ...). Level 5 is all hard types.- **No easy guessing.** Wrong options used to sit around the right one, so "pick the option most like the others" won 40-100% on many types. `build()` now draws a random target for how central the right answer is and re-draws until it matches, wrong numbers are spread evenly below/above the answer (`pick3`), and the hard types use "trap" options (the answer you get by forgetting a step). From Level 3 up, numeric questions have no options in the app: he types the answer (worth 1.5x XP). Every level also hides the choices first ("Think first": 3 seconds on levels 1-2, 5 on levels 3-5), and a wrong tap under 4 seconds gets a reminder to read it all.
- Sheet numbers now make different questions than before the fix (seed `-v3`), so old attempts are left out of the mistake list (see `CUTOFF` in `server.py`).
- **💛 Feelings & Friends** (levels 1-3, `generator/types4.py`): social-emotional reasoning. Reading feelings, best response, where will someone look (what others believe), accident or on purpose, calm-down steps. Each answer's explanation ends with a "Talk about it" prompt for the parent. It is practice of the skill, not a proven EQ booster, and it is not part of Mixed. Options are length-balanced so the longest or kindest-sounding one doesn't give the answer away.
- **🗣 Verbal** and **🧠 Memory & Focus** (levels 1-5, `generator/types5.py`): opposites, same meaning, odd word, word pairs, gap sentences, jumbled letters, ABC order, rhymes, grammar, joined words; remembering pictures, numbers, colours and steps that are shown and then hidden; careful counting and exact matching. Online only (not in the PDF sheets) and not part of Mixed. The word lists are small, so words repeat after a few sheets.
- **Fix-it round** (home): questions missed before today come back, up to 5 at a time, each as a new question of the same kind (new numbers), with no clock and no points. A right answer removes one. Research behind it: `learning-research-2026-12-17.md`.
- **Review** page (top right): plain-English evaluation (guessing/rushing, favourite-letter guessing, too-easy levels, weak types, slow types, trend) and the questions he still has wrong with his answer, the right one and why. The end-of-sheet screen also lists that sheet's mistakes.
- To use a tablet/phone on the same Wi-Fi, open the `http://<laptop-ip>:8000` address the console prints (allow Python through Windows Firewall when asked). Keep the laptop on and the console window open.
- To reset progress, stop the server and delete `practice/progress.db`. To restore, stop the server and copy a file from `practice/backups/` over `practice/progress.db`.

## Pictures and licence

`assets/emoji/` holds Noto Emoji PNGs (Google, Apache-2.0, see `assets/emoji/LICENSE.txt`) used for animals/fruits/vehicles in picture questions.
Keep that licence file with the images if you ever publish sheets, a book or the app.

## Question types (generator v2)

About 40 types now. Picture types in `generator/types2.py`: hidden animal, dot-to-dot letter, paper cut, paper fold and punch, count the pictures,
mirror picture, shadow match, robot path, odd one out (pictures), pattern tile, picture pattern, picture sums, balance puzzle, picture pairs,
Venn diagram, who stands where, clock, money, how many more, place-value blocks, story sums, ordering numbers.
Older shape/number types remain in `generator/make_sheets.py`.

## Moving to a Synology NAS

Not tried on the NAS yet.

1. Add every child on the laptop first: on the NAS, "add a child" and the family report do not open.
2. Stop the laptop app, then copy `compose.yaml`, `practice/`, `generator/` and `assets/` into one folder on the NAS.
3. In Container Manager, create a Project from that folder.
4. On the NAS, run `tailscale funnel --bg --https=8443 8011` as root, send families the new link, and turn the laptop's funnel off.
