# Rent and housing survey (Google Form draft)

Paste-ready text for a Google Form (FINAL_PLAN.md §4 A2, D-21). Wording is kept at about a grade 6–8 reading level. The form asks for **no name, email, phone number or address**. People who want to join a test session use the separate contact form (`contact_signup.md`), so contact details never sit next to these answers.

## Form settings (do these before sharing)

- **Settings → Responses → Collect email addresses: _Do not collect_.**
- **Limit to 1 response: off.** It forces a Google sign-in.
- **Allow response editing: off.**
- Every question except Q1 is **not required**. Nobody has to answer anything.
- **Presentation → Confirmation message:** paste the text under "After the last question" below.
- Responses → link to Sheets, or download the CSV when you are done. Keep the CSV out of git (put it in `data/responses/`, which is git-ignored).

---

## Form title

**Summer sublet survey (UIUC class project)**

## Form description (shown at the top)

> This is a short survey for a class project in CS 470 at the University of Illinois. It takes about 3 minutes.
>
> **What we use your answers for:** We want to learn how much students pay for rent and how they find sublets. We will use the answers to make our test data more like real life. We will also report group results in our class report, like "half of the people who answered have sublet before."
>
> **What we do not collect:** We do not ask for your name, email, phone number or address. Please do not type them in any answer.
>
> **You choose:** Answering is up to you. You can skip any question. You can stop at any time.
>
> Questions? _fill in: the author's preferred contact (course email or GroupMe handle)_

---

## Section 1

**Q1. Are you a UIUC student?** *(Multiple choice, required)*
- Yes
- No

> Go to section based on answer: **Yes → Section 2**, **No → Submit form**.
> (In Google Forms: the three-dot menu on the question → "Go to section based on answer".)

## Section 2: Your place now

**Q2. Where do you live now?** *(Multiple choice)*
- Apartment
- House
- Dorm
- Other…

**Q3. About how much is your rent each month?** *(Short answer)*
- Description: "Just your share, in dollars. For example, 650. If you share a room or an apartment, only count what you pay."
- Response validation: **Number → Between → 0 and 5000**. Error text: "Please type a number of dollars, like 650."

**Q4. How many bedrooms does your place have?** *(Multiple choice)*
- Studio or 1
- 2
- 3
- 4 or more
- Not sure

> Q4 is added to the plan's list. Without it, a rent of $650 could be one bedroom or a whole apartment, which matters for calibrating the synthetic rents (D-13).

## Section 3: Subletting

**Q5. Have you ever sublet your place to someone else?** *(Multiple choice)*
- Yes
- No

**Q6. Have you ever rented someone else's place for a summer or a semester?** *(Multiple choice)*
- Yes
- No

**Q7. Next summer, what do you think you will need?** *(Multiple choice)*
- I need a place
- I'm leaving my place and need someone to take it
- Both
- Neither
- Not sure

**Q8. Last time you looked for a place or for someone to take yours, where did you look?** *(Checkboxes)*
- GroupMe
- Discord
- Facebook
- Friends
- Other…
- I never did this

**Q9. How long did it take?** *(Multiple choice)*
- Less than a week
- 1 to 4 weeks
- More than a month
- I never found anyone
- I never did this

**Q10. Did the person who got the place pay what it was worth, more, or less?** *(Paragraph, optional)*
- Description: "Tell us in your own words. Please do not use any names."

---

## After the last question (confirmation message)

> Thank you! Your answers are saved.
>
> Want to help more? We are looking for people to try our app for about 20 minutes. If you are interested, please fill out this separate form. It is not linked to your answers here: _fill in: link to the contact sign-up form_

---

## How the answers are used (for the author, not part of the form)

| Question | Used for |
|---|---|
| Q3, Q4 | Calibrate `RENT_MEDIAN` / `RENT_SPREAD` in `data/synthetic.py` (median and log-spread of reported rents; D-13). Then rerun `python -m analysis.run_all` and update the report numbers. |
| Q2, Q5, Q6, Q8, Q9 | Describe who answered in the report (share with subletting experience; how people find subletters, which backs up the GroupMe / first-come-first-served baseline). |
| Q7 | Gauge demand on each side for next summer. |
| Q10 | Quoted only in paraphrase, and only if it contains no names. |

Recruiting for round 2 happens through the contact form only. Nothing here identifies a person, so you can't (and shouldn't) follow up on a specific answer.
