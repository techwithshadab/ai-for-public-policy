# 02. Consultation triage

Clusters free-text consultation responses into themes, detects stance, and
quotes every theme to the submissions behind it.

```bash
python src/triage.py                 # text report
python src/triage.py -k 6 --json     # six themes, JSON out
python src/triage.py path/to/your.csv
```

Input is a CSV with `id`, `respondent_type` and `response` columns.

A ministry receiving thousands of responses summarises them by hand, which is
slow and, worse, unauditable: the published summary cannot be checked against
the submissions. This clusters mechanically with TF-IDF and k-means, picks the
two responses closest to each cluster centre so the evidence shown is
representative rather than cherry-picked, and prints the response id beside
every quote.

Stance detection is a transparent cue-word count, not a model. It is crude on
purpose: a reader can see exactly why a response was filed as opposing.

Nothing in the output is generated. If a theme cannot be quoted, it is not a
theme.
