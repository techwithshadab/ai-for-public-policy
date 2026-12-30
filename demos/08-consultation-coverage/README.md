# 08. Consultation coverage

Scores who answered a consultation against who it affects, before anyone
counts themes.

```bash
python src/generate_responses.py            # synthetic respondents
python src/coverage.py --by district
python src/coverage.py --by holding_class
```

## The question before the themes

Demo 02 clusters consultation responses into themes. This asks the prior
question: whose themes are they?

Consultations skew. The people who file a written response to a land records
notification are the ones who can read the notification, have a device, and
know the consultation is open. If one district files a third of the responses
and holds a twentieth of the affected parcels, its themes dominate any summary
that reports theme size, and that summary gets read as the view of the state.

The sample run shows a response base where the metropolitan district runs at
5x its population share, two districts are silent, and large holdings are
over-represented ninefold against marginal ones.

## The honesty rule is about the denominator

A stratum that appears in the responses but not in the reference data is not
scored. It is listed separately, excluded from every share, and reported as
excluded. The alternative is treating a missing denominator as zero or
dropping the rows quietly, and a ratio computed against a denominator you do
not have is exactly the kind of number that ends up in a brief.

Two other lists matter as much as the table:

- **No denominator** — real consultations are full of these: a body that is
  not a district, a category the reference frame never anticipated.
- **No responses at all** — these never appear in a response-driven table,
  which is precisely why they get lost.

Cells below five responses are flagged rather than scored. A ratio from three
responses is arithmetic, not evidence.

## Fixture warning

Every number in `data/reference.json` is invented, including the district
shares. Replace them with affected-parcel or household counts from the
register before describing a real consultation.
