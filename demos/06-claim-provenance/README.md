# 06. Claim provenance audit

Finds every quantitative claim in a draft and checks whether anything backs
it. Exits non-zero when something does not, so it can gate a pull request.

```bash
python src/audit.py                 # audit the fixture draft
python src/audit.py --all           # also list the claims that pass
python src/audit.py --doc mine.md --sources mine.json
```

## Why this exists

A real policy brief went through several rounds of expert review carrying a
nine-line budget table, a fund model with a failure rate and a claim rate, and
a per-circle marginal cost. Every one of those figures had been generated to
fit the argument. None came from a source. They survived review because they
were plausible, internally consistent and formatted like real numbers.

That is the shape of the problem. A language model hands you a number shaped
exactly like the one the sentence needs, and a fabricated figure that fits the
argument is the hardest kind to catch by reading. The defence is not a better
model. It is a gate that will not let a figure into a document unless
something outside the document vouches for it.

## Three outcomes

| Status | Meaning |
|---|---|
| **SOURCED** | A citation marker in the sentence resolves to an entry in the register |
| **UNSOURCED** | No citation marker anywhere in the sentence |
| **BROKEN** | A marker that points at nothing, or a web source with no retrieved date |

`BROKEN` is listed separately because a dangling citation is worse than a
missing one: it reads as sourced to anyone skimming the draft.

## What it deliberately does not do

It does not check that the source supports the claim. A human reads the
source. This catches the figure nobody ever looked up, which is the common
case and the embarrassing one.

## Design notes

Markdown hard-wraps prose, and a citation marker usually sits at the end of a
sentence, often on a different line from the figure it supports. Auditing line
by line marks those sourced figures as unsourced and buries the real failures
among false positives, so the extractor reflows paragraphs first and keeps a
character-to-line map to report the right line.

Section numbers, clause references and bare years are filtered out. They are
structural, not evidential, and flagging them trains people to ignore the tool.
