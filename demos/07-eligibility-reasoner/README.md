# 07. Eligibility reasoner

Decides whether an applicant meets a scheme's criteria and names the clause
that decided it.

```bash
python src/eligible.py              # all four sample applicants
python src/eligible.py --only A3    # one of them
python src/eligible.py --scheme my_scheme.json --applicants mine.json
```

## Three outcomes, not two

Most eligibility unfairness at the counter is not a dispute about the rules.
It is a clerk, or a chatbot, treating an unknown as a no. The applicant has
not been refused on the merits; a field was blank, and nobody told them which
one.

| Outcome | What it carries |
|---|---|
| **ELIGIBLE** | Every criterion, with the clause behind each |
| **NOT ELIGIBLE** | Every failing criterion and its clause, so it can be appealed |
| **CANNOT DETERMINE** | The missing fields, and what evidence would settle each |

Unknown outranks failure. An applicant who looks ineligible on the fields
supplied may still qualify once the blanks are filled, and refusing now denies
them the chance to supply them. The known failures are still reported, so
nobody chases a document that will not change the answer.

Every failing criterion is listed, not just the first. An applicant told one
reason will fix it, come back, and be refused for the next.

## Rules live in data

A criterion is a row: field, operator, value, and the clause it comes from. A
notification that moves a threshold should be a data edit a revenue officer
can check, not a code change only a developer can make.

`data/scheme.json` is a fixture. Its criteria are invented and its `legal_ref`
entries are placeholders. Replace every one with the notified rule before this
goes anywhere near a real application.

## What stays with a person

The decision, wherever the result is anything other than a clean pass on
complete data. The engine lays out the reasoning. It does not hold the
delegation.
