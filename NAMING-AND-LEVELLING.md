# Name, domain and parent levelling form (18 Dec 2026)

Status labels: CHECKED = I ran it. PROPOSAL = my design, not tested with children. UNKNOWN = not found.

## 1. Domain availability (CHECKED with the public .com registry lookup)

Method: a public registry lookup (Verisign RDAP). "Registered" means the name is taken. It does not say whether it is for sale or what it hosts. Confirm at the registrar before paying. The lookup failed on some names and on .in, .ae and .io (UNKNOWN).

| Name | .com |
|---|---|
| puzzlaroo | **not registered** |
| thinksheet.app | not registered (lookup says 404; not the .com registry, so confirm) |
| thinksheet, thinkly, thinkseed, thinkpebble, puzzlenest, thinknest, minipuzzle, puzzlepals, littlethinkers, wondersheet, thinkaroo, logicnest, sproutlogic, puzzlebee, thinkbee, thinkhop, puzzlehop, thinkpip, pippuzzle, kidthink, thinkjoy, wondermind | registered |
| thinkling, thinkies, levelnest, brainsprout, sproutpuzzles, thinksheet.in/.ae/.io | UNKNOWN (lookup failed) |

Lesson: simple "think + word" .com names are nearly all taken. Either use an invented word (like puzzlaroo), or take a different ending (.app, .co, .in) and also buy the .com if it is free.

Trademark: NOT checked for any name. Search the Indian, UAE and US trademark registers before printing a logo. Avoid names close to Logiqids.

## 2. Name direction
- "ThinkSheet" fits worksheets. The product is now an app for ages 4 to 10 with six skills, so "sheet" will mislead later. The rename was declined earlier. This is only if you reopen it.
- The name should be short, easy to say aloud, spelled the way it sounds, and not hint at "IQ" or "genius" (we make no such claim).
- Shortlist to check next: puzzlaroo, plus 5 to 10 new invented words you like. Send me the ones you like and I will check them.

## 3. "From age 4": what the content supports today (CHECKED in code)
- The server accepts ages 4 to 14 (`practice/server.py`, add_kid).
- Levels today: ages up to 7 get levels 1 to 3, older get 3 to 5. There is no level below 1.
- Level 1 questions average about 10 words. A child of 4 or 5 usually cannot read that. Memory and picture questions may suit them better. I have not tested any child under 6.
- So the claim "ages 4 and up" is NOT supported yet. (Superseded: Level 0 now exists; see below.)

PROPOSAL for a 4 to 5 starter band (needs building):
1. A "read it to me" button on every question (browser speech, free).
2. Starter band uses only picture, counting, pattern and memory questions, shorter text, bigger buttons.
3. Parent sits beside the child for the first sessions.

## 4. Parent levelling form (PROPOSAL, about 2 minutes, one per child)

Parent answers; the app picks where to start. It is a first guess only. The app's existing rule corrects it: two scores of 8 or more out of 10 go up a level, two scores of 4 or less go down.

1. Child's age in years and months.
2. Reading: cannot read yet / knows letters and sounds / reads short sentences alone / reads a paragraph alone.
3. Counting: counts to 10 / counts 10 objects correctly / adds small numbers (up to 10) / adds and takes away up to 20 / two-digit sums.
4. Patterns: can continue red-blue-red-blue / can continue a pattern like 2, 4, 6 / can explain the rule of a pattern.
5. Memory: repeats 3 digits / 4 digits / 5 digits forwards.
6. Focus: stays with one activity for about 5 / 10 / 15 / 20 minutes or more.
7. Device: taps the screen easily / needs help.
8. Does your child enjoy puzzles? (a feeling, not a score)

Scoring (PROPOSAL): each answer gives 0 to 3 points per skill group (reading and words, numbers, patterns and logic, memory). Start level per skill = the age's first level, plus one if the points are high, never more than one above. Never lower than the age's first level. Parents tend to overrate, so the cap matters.

Where it lives: a new "start level" per child and skill in the database. The live NAS database holds the children's real history, so this change is built and tested on the laptop first. A backup and your yes come before the NAS.

## 5. Built on the laptop on 18 Dec 2026 (CHECKED by tests; NOT on the NAS)
- Parent quiz: on the laptop's login page, the Parent card has "Parent quiz: set a child's starting level". Five questions (reading, counting, patterns, memory, focus). The result is saved in a new `starts` table (a small addition; existing tables untouched) and used as the first level of each skill.
- Rules in `practice/server.py` (`placement`): the top answer lifts a skill one level at most; only from age 6; never lower than the age's start; a child who cannot read stays at the start in Verbal; zero focus blocks the lift. Ages 4 and 5 are never lifted.
- "Read to me" button on every question except Memory (it would give the sequence away). Uses the browser's own voice; quality depends on the device. Not tested on a phone.
- Level 0 (ages 4 to 5) is built and live on the NAS since 2026-12-18: short, picture-first questions from existing makers, built at Level 1 settings. Only ages 4 and 5 get it; older children are unchanged. Verbal and Feelings still need a grown-up to read, and their small word banks repeat across sheets. It has been checked by generation tests only, never with a real 4 to 5 year old. On 2026-12-18 (local site, not yet published) the website was changed to say 4 to 10 at the owner's request, with a 4 to 5 demo band and a note that those sheets are new and a grown-up reads them aloud. A 6 year old starts at Level 1, not Level 0.
- Memory 'Count carefully' look-alike pairs (star/glowing star, apple/tomato) were swapped for clearly different pairs on 2026-12-18.
- Verbal level 1 repeats removed: all 600 questions are now different. Sheets 1 and 2 (already answered) are unchanged. The sheets from 3 on may change; no child has answered them.
- "Exactly between" now reads "sits right next to both X and Y, in the middle". No answered question was of this kind.
