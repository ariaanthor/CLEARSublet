# Round 2 session script (about 20 minutes, in person)

For FINAL_PLAN.md §5 B2. Round 2 tests whether real subletters and sublessors **understand the prices** and **find them fair** (the midterm grader's request). The questions themselves are built into the app's Results page (D-24), so the answers join to each person's gain.

**Run round 2 on the synthetic demo batch, never on the real batch.** People leaving a place list made-up places, and those must never end up in the real valuation survey (FINAL_PLAN.md §4 A3). In the demo batch, the 12 synthetic subletters (S1–S12) also say what they'd pay for a place listed during a session (D-27). So someone leaving their place can see it wanted by several people and priced above its listed rent, which is the case the grader asked about.

## Before the first person

1. Start the app from the repo root: `streamlit run app/streamlit_app.py`.
2. Open a second tab at `http://localhost:8501/?admin=1`. In **Admin**:
   - If the batch isn't empty, archive it (Admin → Batch).
   - Click **Load a synthetic demo batch**. Tell participants: "these places are made up".
   - Open Results, so participants go straight from sending their answers to their results.
3. Go back to the first tab. It should show the start screen with two big buttons.

## With each person

1. **Read the disclosure aloud** (the same words are on the app's start screen):
   > "This is a class project for CS 470. Nobody pays or rents anything for real. We don't ask your name. We save your answers under a random code and use them only for our class report. You can skip a question or stop at any time."
2. Ask them to **think aloud**. Don't help unless they're stuck for about 30 seconds. Note each time you help, and on which screen. The app records the time spent on each screen (D-28), but not why.
3. **Someone who needs a place:** they tap "I want to rent a place for the summer" and go through dates → places → check → send.
   **Someone leaving their place:** they tap "I'm leaving my place", list a place (made-up numbers are fine), then tap "See what happened to my place". The synthetic subletters have already said what they'd pay for it.
4. On the Results page, **don't explain anything yet.** Let them answer the questions on the page.
5. **Debrief:** go over any question they got wrong, and ask what confused them. Write down quotes word for word.
6. At the "All done" screen, tap **Start the next person** (or reload the tab). This gives the next person a new code and a blank form.

## After each person

Copy the template in `FEEDBACK.md` and fill in: their side (needs a place / leaving a place), whether they have sublet before, where they hesitated, how many times you helped, and quotes. No names or other identifying details. Times are in Admin → Responses.

## After the last person

1. **Summarize round 2 before archiving:** `python -m analysis.run_all --only r2`. It writes `results/r2_*.csv` and `r2_fairness_vs_gain.png`: comprehension, ratings, UMUX-Lite, fairness against each person's own gain, and times. None of them hold IDs, floors, or open text. Read the open-text answers in Admin.
2. Then archive the batch (Admin → Batch), so the real valuation survey starts empty.
3. If you already archived: point the analysis at the archive, e.g. in PowerShell
   ```powershell
   $env:CLEARSUBLET_DB = "data/responses/clearsublet_20261201_150000.db"
   python -m analysis.run_all --only r2
   ```
   and then `Remove-Item Env:CLEARSUBLET_DB`.

`--only e2` refuses a database that holds the demo batch, so synthetic subletters are never reported as the real pilot.

## Data

- The app stores everything in `data/responses/clearsublet.db` (git-ignored).
- Each round-2 answer row also stores what the person was shown when they answered (their place, rent and gain, and the GroupMe comparison), because people who come later can change the batch's outcome (D-28).
