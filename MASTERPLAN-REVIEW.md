# Review of "ThinkSheet Complete Claude Build Masterplan" (18 Dec 2026)

Labels: VERIFIED = checked against our code or a test run today. ESTIMATE = my judgement. UNKNOWN = not checked.

## Verdict
Good plan for a safe, staged product. Its own rule is the right one: "one complete journey first, social and referral off until security and consent gates pass". It was written against OLDER code, so several defects it lists are already fixed or never existed here. Part II (circles, referrals, classrooms, multi-family accounts) is a second product. Do not build it before demand numbers exist.

## 1. Defect claims checked against our code
| ID | Claim | Result |
|---|---|---|
| BUG-01 | v_cut dashed edge indexing | UNKNOWN. Sweep (below) had no sheet failures, but PDF/picture rendering was not run. |
| BUG-02 | n_same answer may be ambiguous | NOT PRESENT (VERIFIED by reading `make_sheets.py:143`): every wrong option is built to have 2+ different digits at the place, so only one option can match. |
| BUG-03 | fixit stops on an item from today | NOT PRESENT (VERIFIED): `still_wrong` sorts oldest first, so the first item from today means all later ones are from today too. |
| BUG-04 | a3_latin explanation assumes clues | UNKNOWN, not read. |
| BUG-05 | No independent proof answers are true | TRUE (VERIFIED). Our tests check structure (4 options, unique, answer in range, explanation present). No separate solver checks the maths. Biggest real gap. |
| BUG-06 | Fallback swaps in an unrelated kind | CODE EXISTS (`make()` falls back to `n_blank` after 16 failed tries). Fired 0 times in 19,800 questions. Low risk now, but it should fail loudly. |
| BUG-07 | Verbal questions repeat | TRUE for Verbal level 1: 60 sheets hold only 40 different question stems (494 of 600 questions are distinct). Other skills and levels pass the 85% check. |
| SEC-01 | Family code and PIN are not commercial-grade | TRUE. Fine for our two children and family; not for strangers' families. |
| SEC-02 | No consent, retention or deletion controls | TRUE. UNKNOWN what the law requires: needs a UAE lawyer. |

Sweep: 7 skills x 5 levels x 60 sheets = 19,800 questions. Zero sheet exceptions, zero kind-swaps, zero duplicate options, every question has an explanation. This proves structure, not that each answer is correct.

## 2. Parts of the plan that are already done (the plan reviewed older files)
- Speed points removed (18 Dec). Fix-it gives a NEW same-kind question each try (18 Dec), now called "Second chance".
- No countdown for the Second chance round.
- Parent weekly report exists (laptop only).

## 3. Conflicts with what is live or decided
- The plan says no raw-score comparison across ages. We just shipped a "Who is ahead this week?" card because you asked for it. It ranks by right answers this week. A 6-year-old and a 9-year-old get different questions, so this is not perfectly fair. Fine for two siblings and cousins you control. Do not ship it to strangers' children as is.
- Plan says Feelings & Friends should have no score. We score it. Decision for you, low priority.
- Price: plan says AED 19/month (about US$5, ESTIMATE). Our open price test is US$9 vs US$7. Neither is validated.
- Your own rule from 13 Nov: no leagues, logins, story layer or school sales before validation numbers. Part II is exactly those. The plan's own pilot (20-50 families) is the validation step.

## 4. What is realistic to build now (no outside approval needed)
A. Quality gates: independent answer checkers for number kinds, a repeat-rate check, a bigger Verbal bank, quarantine instead of silent fallback.
B. Public site: homepage, how it works, six worlds, approach page with honest limits, FAQ, pricing placeholder, sample parent report. A 3-question demo using generated puzzles and no sign-in or personal data. Sign-up form not connected until you choose a service.
C. Draft privacy and terms pages marked "not legally reviewed".

## 5. What cannot be built or signed off by me
- Legal review (UAE child data law, COPPA if US families join). A lawyer must do it. Cost UNKNOWN.
- Multi-family parent accounts with consent, deletion and audit. Buildable, but not safe to open to strangers without an outside security test.
- Real hosting, domain, email and payments need your accounts. Rough monthly cost ESTIMATE: domain US$15/year, hosting US$5-25, email service US$0-20.
- Learning-effect claims. Only "practice on similar puzzles" wording is defensible.

## 6. Recommended order
1. A + B + C now, on the laptop, shown to you before anything is public.
2. Show the site to 5-10 parents. Run the sign-up price test.
3. Only with those numbers: parent accounts, then private circles. Referral and classroom last.
