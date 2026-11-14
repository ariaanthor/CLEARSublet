# Round 2 session script (about 20 minutes, in person)

For FINAL_PLAN.md §5 B2. Round 2 tests whether real subletters and sublessors **understand the prices** and **find them fair** (the midterm grader's request). The questions themselves are built into the app's Results page (D-24), so the answers join to each person's gain.

## Before the first person

1. Start the app from the repo root: `streamlit run app/streamlit_app.py`.
2. Open a second tab at `http://localhost:8501/?admin=1`. In **Admin**:
   - Load the batch: `data/listings.csv` if real listings are in, otherwise the synthetic demo batch (say so to participants: "these places are made up").
   - Open Results (participants go straight from sending their answers to their results).
3. Go back to the first tab. It should show the start screen with two big buttons.

## With each person

1. **Read the disclosure aloud** (the same words are on the app's start screen):
   > "This is a class project for CS 470. Nobody pays or rents anything for real. We don't ask your name. We save your answers under a random code and use them only for our class report. You can skip a question or stop at any time."
2. Ask them to **think aloud**. Don't help unless they're stuck for about 30 seconds; note each time you help, and on which screen.
3. **Someone who needs a place:** they tap "I want to rent a place for the summer" and go through dates → places → check → send.
   **Someone leaving their place:** they tap "I'm leaving my place", list it (made-up numbers are fine), then watch or do one subletter round, then tap "See what happened to my place".
4. On the Results page, **don't explain anything yet.** Let them answer the questions on the page.
5. **Debrief:** go over any question they got wrong, and ask what confused them. Write down quotes word for word.
6. At the "All done" screen, tap **Start the next person** (or reload the tab). This gives the next person a new code and a blank form.

## After each person

Copy the template in `FEEDBACK.md` and fill in: their side (needs a place / leaving a place), whether they have sublet before, time to finish (Admin → Responses), where they hesitated, how many times you helped, and quotes. No names or other identifying details.

## Data

- The app stores everything in `data/responses/clearsublet.db` (git-ignored).
- `python -m analysis.run_all --only e2` writes the ratings and comprehension scores next to each person's gain to `results/e2_pilot_responses.csv`, without IDs, floors, or the open-text answers. Read the open-text answers in Admin.
