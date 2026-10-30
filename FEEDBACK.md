# Pilot feedback log

**Protocol** (about 15 minutes, in person, on the author's laptop; see D-08 and D-17):
0. Before the first participant, open Results in the admin tab (`/?admin=1`). Before each participant, click **Start next participant** in the sidebar.
1. Read the consent line aloud.
2. The participant values the batch while thinking aloud. Note the time the app records.
3. Show the Results page.
4. Ask:
   - (a) Was anything confusing?
   - (b) Did the price explanation make sense?
   - (c) Would you trust this over a GroupMe post?
5. Collect Likert ratings (1–5) on the Results page: fairness and ease, compared with your past GroupMe/Discord subletting.

Copy the template below for each session. Every change you make should link to a `DECISIONS.md` entry.

---

## Round 1 — 2026-10 (before the midterm report)
- **Participants:** 3 UIUC students living in apartments: the author's roommate and two teammates from a CS 444 project. Not screened for subletting experience.
- **Task:** 10 small scenarios prepared by the author, each with 3 subletters and 3 listings.
- **Ratings (averages over the 3):** process 4 / 5 · usability 3.5 / 5. (Per-person ratings and completion times were not recorded here.)
- **Outcome:** in 7 of the 10 scenarios the result was a perfect matching (all three subletters housed); in the other 3, at least one subletter got no place.
- **Resulting change:** usability was the weaker score, so the interface was redesigned for first-time users → D-20.

---

## Template

### P-XX — YYYY-MM-DD
- **Respondent ID:** R-xxxxxx
- **Background:** has sublet before? summer plans? (no identifying details)
- **Time to complete valuation:** _ min
- **Likert:** fairness _ / 5 · ease _ / 5
- **Hard or confusing:**
  -
- **Quotes:**
  > "…"
- **Resulting change:** _what changed_ → D-XX (commit `abc1234`), or "none" with the reason

---

## Summary: feedback → design changes

This table goes into the report's Users & feedback section.

| Feedback (participants) | Change | Decision |
|---|---|---|
| Usability rated 3.5 / 5, below the process (4 / 5); round 1, 3 participants | Step tracker, flow summary in the sidebar, tips and fit badges on the valuation page | D-20 |
| Same | Results lead with the participant's own outcome; ClearSublet blue, FCFS orange | D-20 |
