# Six-minute live demo runbook

For a screen-share slot with no slides. Timings are generous; the whole thing
runs in about five minutes, which leaves room for the thing that always goes
wrong.

## Before you start

```bash
python demos/01-land-record-time-machine/src/generate_village.py
streamlit run demos/01-land-record-time-machine/app.py
```

Have a terminal open in a second window for the closing move.

## 0:00 to 0:45. The problem, in one screen

Open the app. Say the problem while the sidebar loads:

> A Jamabandi tells you what the register holds. It does not guarantee the
> right behind it, which is why a bank will not lend on it and sends the
> borrower to a panel advocate instead. The verification gets repeated at every
> transaction, and it costs about the same whether the plot is half a hectare
> or fifty.

## 0:45 to 2:15. Walk a parcel backwards through a resurvey

Pick **dag 342, epoch 2027**. Set the year to **2029**. It resolves to itself.

Drag the year back to **2020**. It resolves to **112/2**.

Drag back to **2007**. It resolves to **112**.

> Project Jorip is about to renumber roughly eighteen thousand villages. Every
> renumbering breaks the link between the old dag and the new one, and today
> that mapping lives only in the settlement record. This walks it: renumber in
> 2027, split in 2009, each hop carrying its order number.

Point at the chain of events table. The order numbers are the point.

## 2:15 to 3:30. Two readings of the same date

Find a parcel and date where the two panels differ, and read the warning.

> These are not inconsistent. They are answers to different questions. What the
> register said on that date is what a court examining an old deed needs. What
> we now believe about that date is what a lender assessing a chain needs. A
> correction recorded in 2014 changes the second and must never change the
> first, so nothing is ever overwritten.

## 3:30 to 4:45. The grade, and a refusal

Show a grade A certificate. Then find a **grade C** parcel.

> This one the system refuses to certify. One link in its chain was matched by
> name across the resurvey with no order traced, so it is indicative only. A
> confidence score of 0.82 tells a bank nothing. A grade with a published rule
> behind it tells it whether it can lend.

## 4:45 to 5:45. The pattern generalises

Switch to the terminal:

```bash
python demos/04-policy-doc-qa/src/ask.py --calibrate
python demos/04-policy-doc-qa/src/ask.py "What is the groundwater extraction limit in Punjab?"
```

> Same discipline, different problem. The refusal threshold is calibrated
> against questions the corpus can and cannot answer, rather than picked
> because it looked reasonable. If the two sets do not separate, the tool says
> so instead of guessing a number.

## 5:45 to 6:00. Close

> Every demo in the repository is built to say what it does not know. In
> policy, that is the feature.

## If something breaks

- App will not start: `make data` then rerun
- Nothing in a panel: that parcel genuinely has no entry on that date; move the year
- Fall back entirely to the terminal: `make all` runs every demo in sequence
