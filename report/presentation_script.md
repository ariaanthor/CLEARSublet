# ClearSublet: final presentation script (DRAFT, about 10 minutes)

Times are targets. The live demo gets about 3½ minutes because it carries 30% of the grade. Say the lines in your own words. This is a planned conversation, not something to read aloud.

Every number here comes from the report (`report/final.tex`).

**Before recording:**

1. **Record on a copy of the database**, never the real one. Everything you type in the demo is saved, and a demo renter or place would end up in the batch. From the repo root in PowerShell:
   ```powershell
   Copy-Item data\responses\clearsublet.db data\responses\demo.db -Force
   $env:CLEARSUBLET_DB = "data\responses\demo.db"; .venv\Scripts\streamlit.exe run app/streamlit_app.py
   ```
   For a clean retake, stop the app (Ctrl+C) and run both lines again. When you're done recording, close that PowerShell window, so the app goes back to the real database.
2. Open the admin tab at `http://localhost:8501/?admin=1` and tap **Open results**. It's closed in your database.
3. Keep the participant tab (`http://localhost:8501`) on the start screen.
4. Have the slides in another window.

Dry run on a copy (2026-12-07): default dates, **$1,100 for Place 1** (The Rive), "I don't want this place" for the other seven → "You got Place 1 for $1,021 a month. 16 people wanted this place…", and GroupMe "about 2 times out of 10". Other amounts give other results, so practise the exact numbers you'll use.

---

## 1. The problem (0:00–1:00) · Slides 1–2: title, then the GroupMe mock-up

> Every spring, UIUC students who leave for the summer post the same message in every GroupMe and Discord sublet channel. Then they give the place to whoever replies first.
>
> That's fast, but it's a bad way to decide. The person who wants the place most might reply tenth. The person leaving often under-prices because they're in a hurry. And nobody can compare offers.
>
> My project, ClearSublet, replaces the race to reply with a market that sets fair prices. My users are UIUC students on both sides: people who need a summer place, and people leaving theirs.

## 2. What exists already (1:00–2:00) · Slide 3: three related works

> Apps like Homey, SublettingU and Subleasier make listings easier to find and trust. But they still leave who gets the place, and at what price, to the first reply.
>
> Dorm lotteries use random serial dictatorship: random order, fixed prices. That's simple and fair-looking, but it ignores how much each person wants each place.
>
> Spliddit is the closest research app. It divides a fixed rent among roommates. ClearSublet is different: it clears a market between strangers, and every person leaving has a private lowest rent.

## 3. The course concept (2:00–3:15) · Slide 4: the constricted-set figure

> This is the matching market from Chapter 10. Renters are on the left and places are on the right. There's an edge when the dates overlap by at least 30 days.
>
> Here, three renters all prefer the same two places. That's a constricted set, and it's exactly where first-come-first-served goes wrong: whoever replies first takes the place.
>
> ClearSublet runs the DGS ascending auction. It raises prices only on a *minimal* over-demanded set, and stops when the constricted set dissolves. The result is the minimum market-clearing prices, which equal VCG prices. So a renter never gains by lying about what they'd pay.
>
> Why not the alternatives from class? A separate second-price auction per place could make you win two places or none. VCG gives the same prices but as a black box. DGS rounds give me a reason for every price.
>
> I checked it against an independent solver on 500 markets, and it matched VCG prices on all 500. The textbook "raise any constricted set" rule over-priced 17% of them.

## 4. Live demo (3:15–6:45) · Slide 5, then switch to the browser

**Renter side (about 2 minutes):**

> I'm a student who needs a place.
> *(Tap "I want to rent a place for the summer.")*
>
> First, just my dates. Places that don't fit are hidden, so I only answer what matters.
> *(Keep the default dates, May 15 to August 15 → Next. "8 places fit your dates.")*
>
> Now one place per screen, with one question: the most I'd pay each month. This screen is the result of my second redesign. Round 1 said the old single page looked janky and like a prototype, and I wanted someone who rarely uses a computer to manage it. The box starts blank on purpose, so I'm not anchoring anyone. This tip explains why being honest is safe.
> *(Type $1,100 for Place 1, then tap "I don't want this place" for the other seven. Point at the tip: "You will never pay more than the number you type" — two of nine round-2 students missed exactly this.)*
>
> A check screen. I can change anything, then send.
> *(Tap "Send my answers.")*
>
> And the result leads with *my* outcome: which place I got and for how much, plus one sentence on why.
> *(Read it: "You got Place 1 for $1,021 a month. 16 people wanted this place, so its price went up until only one still did." Point out: I typed $1,100 but pay $1,021.)*
>
> That sentence comes straight from the constricted set that raised the price. This is where the network concept shows up for the user.
>
> Below it is what a GroupMe post would have given me. We replay 1,000 random reply orders, because in my sessions people arrive in scheduled order, and that would be unfair to GroupMe.

**Leaver side (about 45 seconds):**

> *(Tap "Start the next person" → "I'm leaving my place.")*
>
> Someone leaving lists their place: dates, listed rent, and a lowest rent that only they ever see. It works as a reserve price, so ClearSublet will never rent their place for less.
> *(Fill it in and tap "Add my place". Stop at "Your place is added". Don't tap "See what happened to my place": nobody has bid on a place listed this late, so it shows "did not get rented".)*

**Questions (about 30 seconds):**

> *(Do this on the renter's results page, right after the GroupMe line and before "Start the next person": scroll down to the questions. Then do the leaver side.)*
>
> After the midterm, my grader asked whether people actually *understand* these prices and find them *fair*. So the results page asks why your price is what it is, whether typing a higher number would have raised your rent, and whether prices above the listed rent are fair. The answers are stored next to what each person was shown.

## 5. Users and feedback (6:45–7:45) · Slide 6: the timeline; Slide 7: round-2 results

> Round 1 had three students living in apartments. They rated the process 4 out of 5 and usability 3.5. Their complaints were about looks: monotone color, janky boxes. That gave us the blue-and-orange theme, cards, and results that lead with your own outcome.
>
> Then I rebuilt it for anyone: a start screen by side, one place per screen, bigger text, and every sentence held near a grade-7 reading level by an automated test.
>
> Rehearsing a session caught two problems: the GroupMe comparison was stacked against GroupMe, and a newly listed place had nobody competing for it.
>
> Recruiting was the hard part. Few people answered requests to take part, so I worked with people I could ask in person. No real valuations came in for the evaluation batch. So, with my professor's approval, I added 30 synthetic renters to the batch so participants could see real competition. They aren't marked on screen, and I treat every result from that batch as synthetic demand.
>
> For round 2, I ran a short version in person on my laptop with ten students: teammates from two other courses, CS 444 classmates, and my roommate. Five need a place this summer, three are leaving one, and two neither. Being people I know, they may have been a bit kind, and most are technical students. They read one worked example, where a $900 place goes for $930 because two people wanted it, and answered the comprehension and fairness questions. Between 67 and 78% got each comprehension question right. The hardest one: two of nine thought typing a higher number raises your own price, "like a normal bid." They rated the price and the procedure 4 out of 5, but prices above the listed rent only 3. Everyone also tried the app on my laptop. Most just said they liked it, and the people who'd used the pre-midterm version said it was much improved. I didn't time them or run the usability questionnaire, though, so there's no new score to put next to round 1's 3.5.
>
> What it changed: these are planned, not built yet. Say plainly that you can pay less than your own number, show why a price rose step by step, and tell people leaving how many people want their place.

## 6. Results (7:45–9:15) · Slide 8: E3 curve; Slide 9: the evaluation table

> In simulation, first-come-first-served loses 9% of the possible value with little competition, rising to 26% at three renters per place. It's driven by constricted sets, not by date overlap.
>
> For the evaluation, I scanned public UIUC sublet pages and drafted 8 real summer-2027 places, from a $750 room to a $1,275 studio. Then I ran the 30 synthetic renters on them. ClearSublet created $5,400 a month against a GroupMe average of $3,592. That's a 33% gap. Nobody is envious under ClearSublet, versus 24 people under GroupMe.
>
> **What didn't work:** almost all of that gain goes to the people leaving. Every place cleared 22 to 49% above its listed rent. Renters as a group got about $1,200 against $1,700 under GroupMe, and 26 of 30 renters do worse than their GroupMe average. The market is more efficient, but a renter usually sees a higher rent. Round 2 points the same way: students mostly understood why prices rise, but prices above the listed rent were the part they accepted least.

## 7. Wrap-up (9:15–10:00) · Slide 10: three takeaways

> To sum up:
> 1. ClearSublet turns a GroupMe post into a Chapter 10 matching market with provably minimum, honest-to-report prices.
> 2. A first-time user goes from "I need a place" to a price and its reason in a few plain screens.
> 3. It recovers a third of the value GroupMe wastes, but in a crowded market that value goes to the people leaving, not to renters.
>
> Next, I'd test it on a real sublet season, and try a cap on how far a price can rise above the listed rent to give some of that value back to renters. Thank you.

---

### Slides

The deck is a Claude artifact: https://claude.ai/artifact/DivxyojtsWw36m7mnjvXGg (Share › Export downloads it as PDF or .pptx). Each slide's speaker notes hold a short version of these lines.

1. Title
2. The problem: a GroupMe mock-up (no real names) and three reasons first-reply is bad
3. Related work: three rows, what each does and what it misses
4. Course concept: the constricted-set figure (synthetic batch)
5. Live demo: the four steps; switch to the browser here
6. Users and feedback: round 1 → redesign → rehearsal → round 2, one change under each
7. Round 2: 67–78% correct, 2 of 9 on the higher-number question, fairness 4 / 4 / 3, P03's quote
8. Simulation (E3): FCFS loss 8.9% → 26.4% as competition grows
9. Evaluation table: 8 real-world places, 30 synthetic renters
10. Three takeaways
