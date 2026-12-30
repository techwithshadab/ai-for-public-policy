# AI for Public Policy

Working AI tools and workflows for public policy problems, built around one
rule: **the tool must be able to say what it does not know.**

Most AI demos for policy work answer everything. In policy that is the failure
mode, because a confident wrong answer about what a rule says, what a record
held, or what a consultation concluded is worse than no answer at all. Every
demo here refuses, withholds or grades its own output when the evidence does
not support it.

The anchor demo is a **Land Record Time Machine** for Assam, built for
Problem Statement 2 of the India Conference at Harvard Policy Hackathon 2027.
The others are smaller, reusable workflow pieces from the same build.

> All data in this repository is synthetic. No real land record, consultation
> submission or personal data is used or reproduced anywhere.

---

## The demos

| # | Demo | What it does | What it refuses to do |
|---|------|--------------|----------------------|
| [01](demos/01-land-record-time-machine) | **Land Record Time Machine** | Rebuilds how a land parcel's record stood on any past date, walking back through partitions, resurvey renumbering and erosion | Issue a certificate for a chain it had to infer |
| [02](demos/02-consultation-triage) | **Consultation triage** | Clusters free-text consultation responses into themes with stance, every theme quoted to the submission it came from | State a finding it cannot quote |
| [03](demos/03-indic-register-extraction) | **Indic register extraction** | Reads scanned Assamese and Bengali registers with a published accuracy floor and provenance on every field | Guess a field it read below the floor |
| [04](demos/04-policy-doc-qa) | **Grounded policy QA** | Answers questions over a policy corpus using only retrieved passages, with a calibrated refusal threshold | Answer a question the corpus does not support |
| [05](demos/05-notification-diff) | **Notification diff** | Compares two versions of a government notification and separates substantive change from drafting | Bury a changed obligation in a wall of redlines |
| [06](demos/06-claim-provenance) | **Claim provenance audit** | Finds every figure in a draft and checks it against a sources register; exits non-zero so it can gate a pull request | Let an unsourced number reach a reader |
| [07](demos/07-eligibility-reasoner) | **Eligibility reasoner** | Decides a scheme application and names the clause that decided it, with the rules in data rather than code | Read a blank field as a refusal |
| [08](demos/08-consultation-coverage) | **Consultation coverage** | Scores who answered against who is affected, flagging skew and silence before themes get counted | Compute a share against a denominator it does not have |
| [09](demos/09-notification-watch) | **Notification watch** | Standing job around demo 05: hashes tracked sources, reports a change once, leads with the substantive ones | Report an unreachable source as unchanged |

## Quick start

```bash
git clone https://github.com/techwithshadab/ai-for-public-policy
cd ai-for-public-policy
pip install -r requirements.txt

# 1. the anchor demo, in a browser
python demos/01-land-record-time-machine/src/generate_village.py
streamlit run demos/01-land-record-time-machine/app.py

# 2-5. the rest, in a terminal
python demos/02-consultation-triage/src/triage.py
python demos/03-indic-register-extraction/src/extract.py --pages 4
python demos/04-policy-doc-qa/src/ask.py --calibrate
python demos/04-policy-doc-qa/src/ask.py "What is the time limit for a certified copy of the Jamabandi?"
python demos/05-notification-diff/src/diffnote.py
```

Or `make demo` for the anchor and `make all` to run every terminal demo in turn.

## Why the Time Machine

Assam's record of rights is presumptive. The Jamabandi reports what the
register holds; it does not guarantee the right behind it. Lenders therefore
decline it and send the borrower back to a panel advocate, and the same
verification is repeated at every transaction, privately, at the borrower's
cost. That cost barely moves with the size of the plot, so it falls hardest on
the smallest holders, and more than 85 per cent of Assam's farmers are small or
marginal, holding about 0.36 hectares on average.

The hard part is the past. History sits in paper registers, mutation orders and
map sheets in Assamese and Bengali script, and no single place links old dag
numbers to new ones. Project Jorip, launched under Mission Basundhara 4.0 on
26 December 2026, begins Assam's first systematic resurvey since the 1960s,
roughly 18,000 villages over four years. Every village it touches renumbers its
dags. The mapping from old number to new sits with the survey party for a
matter of weeks, and after that it has to be reconstructed by hand.

The Time Machine is the data structure that makes that reconstruction a query
instead of a search: a bitemporal store, a typed lineage graph, and a
reliability grade on every answer.

## The idea that makes it work

Two time axes, kept apart:

- **valid-time** when a right took effect, from the date of the order
- **record-time** when the register actually recorded it

Conflating them is why past-date questions are hard. Keeping them separate
means two different questions get two different, correct answers:

> *What did the register say on 12 March 2004?* The reading a court examining
> an old deed needs. Filters on record-time.
>
> *What do we now believe was true on 12 March 2004?* The reading a lender
> assessing a chain needs. Filters on valid-time at the latest record-time.

Nothing is ever overwritten, so an error and the correction that superseded it
both stay readable for ever.

## Grades, not confidence scores

Every rebuilt view carries a grade an auditor could apply without help:

| Grade | Rule | Use |
|-------|------|-----|
| **A** | Every transition is backed by an order with a number and a date | Certifiable |
| **B** | Chain complete, but something rests on a register entry with no retrievable order | Certifiable with the gap disclosed |
| **C** | A link was inferred, or a field fell below the accuracy floor | Indicative only, not issuable |

A confidence score of 0.82 tells a bank nothing. A grade with a stated rule
behind it tells it whether it can lend.

## Documentation

- [docs/workflows.md](docs/workflows.md) — the AI tool stack, stage by stage, and what each stage should never be used for
- [docs/recipes.md](docs/recipes.md) — five end-to-end runs: fact-checkable brief, consultation response, record reconstruction, defensible decision, keeping up with a changing rule
- [docs/demo-script.md](docs/demo-script.md) — a six-minute live screen-share runbook

## Licence

MIT. See [LICENSE](LICENSE).

## Author

Shadab Hussain ([@techwithshadab](https://github.com/techwithshadab)).
Built with Sabika Mehdi and Talib Mehdi for the India Conference at Harvard
Policy Hackathon 2027, Problem Statement 2, in collaboration with the
Department of Innovation, Incubation and Start-Ups, Government of Assam.
