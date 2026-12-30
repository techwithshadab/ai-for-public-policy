# The workflow

A policy brief, a tracker or a dashboard is the visible output. The workflow
that produces it is where the quality comes from, and where the failure modes
live. This is the pipeline behind the demos in this repository, the tools used
at each stage, and, for each stage, the thing the tool must never be allowed to
do.

The last column is the important one. Every stage below can be made to produce
something plausible and wrong, and a policy audience cannot tell the
difference by reading it.

---

## Stage 1. Frame the problem

Decide what is actually being asked, and what would falsify the answer, before
retrieving anything. Most bad policy analysis is a well-researched answer to a
question nobody asked.

| Tool | Use |
|------|-----|
| Claude, with MCP connectors | Interrogate the problem statement, surface what the proposer has already decided versus what is genuinely open |
| Miro, tldraw | Stakeholder and systems maps, who gains and who loses |
| Mermaid | Commit the system diagram into the repository as text, so it versions |

**Never:** accept the problem as framed by whoever is funding the answer. In
the Assam brief, the Department had already settled that it wanted APIs. What
was unsettled, and what the work turned on, was liability.

## Stage 2. Gather evidence

| Tool | Use |
|------|-----|
| Web search, Parallel Search | Current state: who holds an office, what a scheme funds, what changed this month |
| Consensus, PubMed, Scholar Gateway | Peer-reviewed evidence on whether the intervention class works at all |
| Official portals direct | Statutes, notifications, gazettes, scheme guidelines, departmental dashboards |
| Notion | One page per claim, with its source, so the brief can be audited later |

**Never:** let a model supply a number. Every figure in a policy document
should be traceable to a named source you have opened. A model will produce a
number shaped exactly like the one you need, and it will be wrong in a way
that is undetectable until someone checks.

The test that caught this on a real brief: list every quantitative claim, and
next to each write the source. Any row where the source is "the model said so"
gets deleted or replaced. On the first pass of the Assam brief, that deleted a
nine-line budget table, a four-parameter actuarial model and six headline
statistics. The brief got better, because what replaced them was the method
with the parameters named and left open.

## Stage 3. Work the data

| Tool | Use |
|------|-----|
| Python, pandas, scikit-learn | Anything where the result must be reproducible by someone else |
| Hugging Face | Models and datasets; Spaces when a demo needs to be reachable by link |
| AIKosh, Bhashini | Indic language models, on state infrastructure, where records are sensitive |
| Google Sheets | Where the counterpart works in spreadsheets, which in government is usually |

**Never:** do arithmetic in prose. If a figure is computed, compute it in code
that is in the repository, so the calculation can be re-run and argued with.
Demo 01 generates its own dataset for exactly this reason: the claims about it
can be checked by running it.

## Stage 4. Build the thing

| Tool | Use |
|------|-----|
| Claude Code | The build itself, with tests written alongside, not after |
| Streamlit | Fastest route from a working engine to something demonstrable in a browser |
| Lovable | When the output needs to be a deployed app rather than a local demo |
| SQLite | Underrated for policy prototypes: one file, no server, ships inside the repo |

**Never:** build the interface first. Demo 01's engine was correct and tested
before a line of UI existed, which is why the UI took an hour. A demo built
the other way round is a screenshot with a database behind it.

## Stage 5. Make it admit what it does not know

This is the stage most AI policy tools skip, and it is the one that decides
whether anybody can rely on the output.

| Pattern | Where it is in this repository |
|---------|-------------------------------|
| Grade the answer against a published rule | `demos/01` A, B and C grades |
| Withhold below an accuracy floor rather than guess | `demos/03` field extraction |
| Refuse when retrieval is too weak to support an answer | `demos/04` similarity floor |
| Quote the source for every claim | `demos/02` theme evidence |
| Separate substantive change from noise | `demos/05` clause classification |
| Calibrate the threshold instead of choosing it | `demos/04 --calibrate` |

**Never:** report a confidence score as though it were a decision rule. A
bank cannot act on 0.82. It can act on "grade A, every transition backed by a
numbered order, and the realised error rate for grade A was published last
quarter at under one per cent."

## Stage 6. Communicate

| Tool | Use |
|------|-----|
| Claude | Drafting, then rewriting in your own voice |
| Gamma, Canva, Figma | Where a deck or a visual is genuinely the deliverable |
| Docs and Sheets connectors | Where the counterpart will edit what you send |

**Never:** let the model's voice ship. Its register is fluent, even and
slightly inflated, and policy readers have learned to discount it. Draft with
it, then rewrite. Several venues now run submissions through AI detectors, but
that is the smaller reason. The larger one is that a brief written in nobody's
voice persuades nobody.

## Stage 7. Ship and keep honest

| Tool | Use |
|------|-----|
| GitHub Actions | CI that actually runs the demos, so the repository cannot rot silently |
| Scheduled checks | Re-run against live sources; sources change and briefs go stale |
| A stopping rule, written down in advance | The discipline that makes the rest credible |

**Never:** ship without a stopping rule. State in advance what result would
mean the idea is wrong. In the Assam brief: if twelve months in two circles
cannot lift the grade A share above baseline, or lenders do not change their
workflow although a certificate is available, the design is wrong and should
be published as such rather than scaled.

---

## The short version

1. Frame it yourself, do not inherit the framing
2. Every number has a named source, or it is deleted
3. Compute in code, not in prose
4. Engine before interface, tests before UI
5. The tool must be able to refuse
6. Rewrite the model's draft in your own voice
7. Decide in advance what would prove you wrong

---

## Where each demo sits in the stages

| Stage | Demos |
|---|---|
| 2. Gather evidence | 03 register extraction, 04 grounded QA |
| 3. Work the data | 01 Time Machine, 02 consultation triage, 08 consultation coverage |
| 4. Build the thing | 01 Time Machine, 07 eligibility reasoner |
| 5. Make it admit what it does not know | 01 grades, 03 accuracy floor, 04 calibrated refusal, 07 cannot-determine, 08 missing denominator |
| 6. Communicate | 06 claim provenance audit |
| 7. Ship and keep honest | 05 notification diff, 06 in CI, 09 notification watch |

For these stages run end to end as five concrete pieces of work, see
[recipes.md](recipes.md).
