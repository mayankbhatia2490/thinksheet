# How ThinkSheet decides things, and why

The reference for improving the app. Change a rule in the code, then change its row here and add a line to the change log.

**Basis** says how much to trust each rule:

- **Research:** a study supports the idea (numbers in [References](#references)). The exact numbers we use are still our own.
- **Our choice:** sensible, but no study behind it and not yet tested on children. Change it freely if real use says so.

Code names are in `practice/server.py` unless another file is given.

## Aim

Children practise thinking skills, find out why an answer is right, and come back to what they missed. It is practice. It has not been shown to raise IQ, grades or focus.

## Levels

| Rule | Why | Basis | Code |
|---|---|---|---|
| Ages up to 7 start at level 1 (levels 1-3 open). Ages 8 and up start at level 3 (3-5 open) | Start where the child can succeed | Our choice | `levels` |
| Two sheets in a row scoring 8/10 or more: up one level in that skill | One good sheet can be luck | Our choice | `skill_levels` |
| Two in a row of 4/10 or less: down one, never below the starting level. A middle score resets the count | Avoid long failure | Our choice | `skill_levels` |
| Only a finished sheet counts, first tries only | Repeating cannot raise a level | Our choice | `skill_levels` |
| 8/10 on a harder sheet in free practice moves the child up at once | Already proven | Our choice | `skill_levels` |
| A child can climb past the age levels, up to 5 (Feelings & Friends stops at 3) | Ability matters more than age | Our choice | `allowed`, `TOP` |

## How each level is built

The levels are our own judgement. They are not matched to a school syllabus or tested on children.

Question types per sheet set (a sheet takes 10 questions from them, `build` in `generator/make_sheets.py`):

| Skill | Levels 1-3 | Levels 4-5 | Where |
|---|---|---|---|
| Numerical Ability | 15 | 12 | `make_sheets.py`, `types2.py`; 4-5 in `types3.py` |
| Analytical Thinking | 13 | 11 | same |
| Visual | 16 | 8 | same |
| Verbal | 10 | 10 | `types5.py`, all five levels |
| Memory & Concentration | 10 | 10 | `types5.py`, all five levels |
| Feelings & Friends | 5 | no levels 4-5 | `types4.py` |

**What makes a level harder**

| How | Example |
|---|---|
| Bigger numbers | Story sums start with up to 9, 14 and 20 things at levels 1, 2, 3 |
| New patterns | Number series: adding and taking away, then doubling and growing steps, then numbers mixed with letters |
| Different, multi-step types at levels 4-5 | Two-step stories, age puzzles, mystery numbers |
| Harder words | Opposite of "day" (1), "hard" (3), "ancient" (4), "humble" (5) |
| Longer memory | The number to remember has 3, 4, 5, 6, 7 digits |
| More people or clues | Who is tallest: 3 children at level 1, 4 with mixed-up clues at 2, both ways of wording at 3 |
| Closer wrong choices | Missing tile: from level 2 each wrong tile matches the animal or the colour, or neither |
| Turned round or two patterns | Picture pairs run backwards at level 3; letter pairs follow two patterns at level 5 |

**Word and scene lists.** Each item is tagged with its lowest level. A higher level draws from that level and all below it (`pick`), so a level 5 sheet can include level 1 items.

| List | Items per level |
|---|---|
| Opposites | 8, 7, 6, 6, 6 |
| Meanings | 6 at each |
| Other word types | 4 at each |
| Feelings scenes | 3, 4, 3 (levels 1-3) |

**Types where the level changes nothing** (the code never reads it):

| Skill | Same across levels 1-3 | Same at levels 4 and 5 |
|---|---|---|
| Numerical Ability | 3 of 15: `n_same`, `n_missing`, `n_dice` | 3 of 12: `n3_unknown`, `n3_digits`, `n3_time` |
| Analytical Thinking | none (`v_odd_pic` steps up at level 2 only: too few pictures for a third step) | none |
| Visual | 3 of 16: `v_shadow`, `v_sides`, `v_tower` | 2 of 8: `v3_shapeseq`, `v3_matrix` |

**Small banks at the harder levels.** Words that are odd one out and word pairs: 12 each at level 2 and at level 3 (`ODD_HARD`, `ANALOGY_HARD`). Picture pairs: 4. "Which MUST be true" at level 5: 10 (`IFTHEN_HARD`).

## What comes next

| Rule | Why | Basis | Code |
|---|---|---|---|
| Play picks the skill not played for longest | All skills get a turn | Our choice | `progress` (`queue`) |
| Every 5th stop is a test: score at the end | Check without help | Research [2], loosely | `playStop` in the page |
| 10 questions a sheet | Short enough for a young child | Our choice | `build` in `generator/make_sheets.py` |
| Daily goal: 10 right answers | A clear place to stop | Our choice | `goalCard` |

## While answering

| Rule | Why | Basis | Code |
|---|---|---|---|
| Right or wrong at once, with a reason | Explanations teach more than a tick | Research [1] | `/api/answer`, `why` |
| Answer options appear after "Think first": 3 seconds at levels 1-2, 5 from level 3. Not on typed or memory questions | Read before tapping | Our choice | `show` in the page |
| Question clock: 30, 40, 60, 75, 90 seconds for levels 1-5. Being quick earns nothing and running out costs nothing | A nudge without a penalty or a reward | Our choice; research on timing is disputed [5] | `LIMIT` |
| From level 3, many number answers are typed in, with no options | Harder to guess | Our choice | `build` (`typein`) |

## Fix-it round

| Rule | Why | Basis | Code |
|---|---|---|---|
| A question stays on the list until its latest answer is right | Mistakes get a second go | Research [2] | `still_wrong` |
| Each try is a new question of the same kind, with new numbers (try 1, try 2, ...). The same try number always gives the same question | The child must work it out, not remember the letter | Our choice | `fixit`, `variant`, `get_variant` |
| A try is filed under the missed question, so one right answer on a new question takes it off the list | Keeps the list and the stars simple | Our choice | `/api/answer` |
| It returns from the next day, not the same day, and a wrong try also waits until tomorrow | Spacing out the practice | Our choice; [2] did not compare these | `fixit` |
| Up to 5, no clock, no points | Short and calm | Our choice | `fixit` |

## Points and rewards

Kept small on purpose: expected rewards may lower a child's own interest [4].

| Rule | Code |
|---|---|
| Right: 10 points at level 1, plus 5 for each level above. Typed: 1.5 times that. Speed adds nothing | `xp_for` |
| Wrong: 2 points for trying. Repeating a question: nothing | `xp_for`, `history` |
| Sheet bonus: 50 for all right, 20 for 70% or more | `bonus` |
| Stars: 3 for all right, 2 for 7 or more, otherwise 1. A better second try can add stars | `progress` |
| Weekly players board ranks by right answers, so effort counts | `board` |

## Making questions fair

| Rule | Why | Code |
|---|---|---|
| Sheets come from code. The same skill, number and level give the same sheet | Repeatable | `build` |
| How alike the right answer is to the other options is set at random | The options should not give it away | `centrality` |
| A number answer is equally likely to be the smallest, biggest or in between | "Pick the middle one" must not work | `pick3` |
| An answer is marked only against the question shown | Safe after an update | `sig` |
| An old mistake is shown again only if the question is still the same | Safe after an update | `same_question` |

## What the parent is told

All thresholds here are our choice.

| Shown | When | Code |
|---|---|---|
| "Too early to tell" | Fewer than 30 different questions answered | `analysis` |
| "Read with care" (guessing) | 15% or more of the last 60 answers were wrong in under 4 seconds | `analysis`, `GUESS_MS` |
| Skill verdict, from the last 20 answers | Under 10: not enough. 1 in 5 quick wrong: guessing. 80% up: strength. Under 50%: needs help. Else growing | `analysis` |
| Tips such as favourite letter, weak question types, improving | See the code | `review` |

## Known gaps

1. Whether every marked answer and wording is correct is **unknown** for most question types. The tests check structure, not meaning.
2. Whether a young child understands each reason is unknown.
3. A Fix-it question for a kind with a small word list (Verbal, Feelings) may still repeat the same words. Fixed for number and picture questions.
4. A sheet finished before its questions changed still shows as done, and its new questions add no points.
5. The answer time comes from the child's device. It is no longer used for points, but it still feeds the "guessing" tip.
6. Nothing measures whether the children understand more. See below.
7. Word lists are small, so a child soon sees repeats and may remember the answer.
8. The harder level 2, 3 and 5 questions have not been tried on a child. They may be too hard, or not harder in practice.
9. A 7-digit number at memory level 5 may be too hard for a 9-year-old. Not checked against research.

## How to improve

1. Pick one thing, from real use: a confusing question, or a number below.
2. Change the rule or the question code.
3. Run both checks:

        python practice/test_server.py
        python generator/make_sheets.py --selftest

4. Update this file.

**Numbers to watch** after 2-3 weeks of use:

- How many Fix-it questions come out right.
- Whether **new** questions of the same type improve. This is the better sign of understanding.
- Share of quick wrong taps (guessing).
- Questions a child cannot explain to you, even after reading the reason.

**Writing a new question type:** give it a reason a child can read, four different options and a readable name (`LABEL`). Do not copy questions from other products.

## References

Labels: **read** = that part of the source was read; **summary** = from a search or page summary only. Checked 17 December 2026. Most studies used older children or adults. More detail: [the research note](learning-research-2026-12-17.md).

1. [Wisniewski 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC6987456): feedback helps (read); explaining feedback helps more than right/wrong (summary).
2. [Franzoi 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12372469/): testing yourself beat re-reading at ages 10-11, small sample (read).
3. [Bisra 2018](https://www.Gwern.net/doc/psychology/spaced-repetition/2018-bisra.pdf): explaining your own thinking helps (summary). Not built: ask "why did you pick that?" when you sit together.
4. [Deci 1999](https://pubmed.ncbi.nlm.nih.gov/10589297/): rewards and children's own interest; disputed (summary).
5. [EdWeek 2024](https://www.edweek.org/teaching-learning/do-timed-tasks-really-worsen-math-anxiety/2024/08): timed work and anxiety; disputed (summary).

## Change log

| Date | Change | Why |
|---|---|---|
| 17 Dec 2026 | Fix-it round added | Practise recalling what was missed |
| 17 Dec 2026 | This reference written | One place for the rules |
| 17 Dec 2026 | Level guide added | Show how difficulty is built and where it is flat |
| 17 Dec 2026 | Reasoning types made harder at levels 2, 3 and 5; answers now store which question they were for | A higher level should ask more |
| 18 Dec 2026 | Fix-it gives a new question of the same kind each try; speed points removed (every child's XP is lower by 2 for each quick right answer they earned before) | Stop the letter being learned; do not reward rushing |
