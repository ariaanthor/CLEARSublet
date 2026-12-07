# Round 2, short async version (about 5 minutes, online form)

A fallback for `round2_session_script.md` when people can't come to an in-person session. The app is not deployed (D-08: it runs on the author's laptop), so this version does **not** have people use ClearSublet. Instead it shows one worked example and asks the round-2 questions about it, with the same wording as the app (`app/ui.py`) wherever possible.

**What it measures:** price comprehension and fairness, which is what the midterm grader asked for. **What it doesn't:** UMUX-Lite. Rating "easy to use" for an app you haven't used isn't valid, so UMUX-Lite comes only from in-person sessions. Report the two sources separately (see "In the report" below).

Build it in Google Forms, Qualtrics or Microsoft Forms. Turn **off** email collection and sign-in, so the form stays anonymous like the app (no names; see the disclosure).

---

## Form text

### Page 1: About this form

> This is a class project for CS 470 at UIUC. It takes about 5 minutes. We don't ask your name or email, and we use the answers only for our class report. You can skip any question or stop at any time.

**0a. Have you ever sublet a place, or rented one as a subletter?** Yes / No
**0b. Which describes you best this summer?** I need a place / I'm leaving my place / Neither

### Page 2: How ClearSublet works (the example)

> ClearSublet is a way to sublet summer places without haggling in GroupMe.
>
> - **People leaving a place** list it with its rent and the lowest rent they'd accept, which stays private. ClearSublet never rents a place for less than that lowest rent.
> - **People who need a place** say the most they'd pay for each place they like.
> - ClearSublet then gives each person at most one place and sets the prices. When more than one person wants the same place, its price goes up, but only as far as needed to settle who gets it.
>
> **The example.** Two places and two people:
>
> | | Place A | Place B |
> |---|---|---|
> | Listed rent per month | $900 | $850 |
> | Lowest rent the leaver accepts | $900 | $850 |
> | Most **Jordan** would pay | $1,050 | — (doesn't want B) |
> | Most **Riley** would pay | $980 | $900 |
>
> **What happened:** Jordan got Place A for **$930** a month. Riley got Place B for **$850** a month.

(Check, for you only: Riley gains $900 − $850 = $50 at B, so A's price rises until Riley would gain no more there: $980 − $50 = $930. That's the lowest price at which Riley is happy with B, which is how the app's DGS prices work (`clearsublet/market.py`, with lowest rents as floors). Jordan's $1,050 doesn't change Jordan's price. The lowest rents equal the listed rents here only to keep the example simple. In the app, they can be lower.)

### Page 3: Questions about the example

Shuffle the choices in Q1–Q4 if the form tool allows. Keep "Not sure" last.

1. **Why did Place A cost $930?**
   - More than one person wanted it, so the price went up. ✅
   - The person leaving the place picked this price.
   - The app picked a price at random.
   - Not sure
2. **If Jordan had typed $1,200 for Place A instead of $1,050, would Jordan have paid more?**
   - Yes / No ✅ / Not sure
3. **Place A cost more than its listed rent. Why?**
   - More than one person wanted it ✅
   - The app made a mistake
   - The person leaving the place raised the price
   - Not sure
4. **Could ClearSublet have rented Place A for less than its lowest rent ($900)?**
   - Yes / No ✅ / Not sure

Q1–Q3 match the app's `q_reason` (the "contested" case), `q_higher` and `q_above`. Q4 matches `q_floor`.

### Page 4: What do you think? (1 = Strongly disagree … 5 = Strongly agree)

5. The price Jordan paid was fair.
6. The way ClearSublet sets prices is fair.
7. ClearSublet's prices sometimes go above the listed rent. That is fair.
8. I would use ClearSublet instead of posting in GroupMe.

Q5 is the app's `fair_outcome` as seen from outside. Q6–Q8 match `fair_procedure`, `fair_above_rent` and `prefer_over_groupme` word for word.

### Page 5: Anything else? (optional)

9. What was hard or confusing?
10. What would you change?

---

## Scoring

- **Comprehension:** 1 point for each ✅, 0 for any other answer, including "Not sure". Report the share correct per question, not only the total. Q2 is the hardest one and the most informative.
- **Fairness and preference:** report the median and the spread for each item. With a small n, show the counts for each of the five answers.
- Export the form as CSV into `data/responses/` (git-ignored) and keep it out of git.

## In the report

- Say plainly that async participants answered about a worked example and didn't use the app, and that in-person participants used it. Report n for each group.
- Don't pool Q5 with the in-person `fair_outcome`. One rates someone else's price, the other rates the person's own price.
- UMUX-Lite: in-person participants only, with their n.
