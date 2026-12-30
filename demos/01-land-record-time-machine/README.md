# 01. Land Record Time Machine

Rebuilds how a land parcel's record stood on any past date, walking back
through partitions, resurvey renumbering and erosion, and states how far the
answer can be trusted.

```bash
python src/generate_village.py      # build the synthetic village
streamlit run app.py                # the demo UI
python -m pytest tests -q           # 7 tests
```

## The data structure

**Two time axes.** Every row carries `valid_from`/`valid_to`, taken from the
date of the order that created the right, and `record_from`/`record_to`, taken
from when the entry reached the register. Nothing is overwritten: a correction
closes the previous row in record-time and opens a new one, so an erroneous
entry and its correction are both readable for ever.

**Lineage as a typed graph.** Renumbering, splits, merges, corrections and
erosion-related extinction are edges carrying order numbers, dates, issuing
authority and a source pointer. A query on a post-resurvey dag walks the edges
backwards to the ancestor that existed on the date asked about.

**A grade on every answer.** A, B or C, by a rule in `timemachine.grade_chain`
that an auditor could apply without reading the code.

## The worked example

The synthetic village contains the case from the policy brief:

```
dag 112                     settled 1996
  └── inheritance 2003      order MUT/…, Circle Officer
  └── SPLIT 2009            order PART/…, into 112/1 and 112/2
        └── RENUMBER 2027   order JORIP/…, 112/2 becomes 342
              └── EXTINGUISH 2031   erosion, char area survey
```

Querying dag 342 for its position in 2007 walks RENUMBER back to 112/2, then
SPLIT back to 112, and returns the pre-partition state with both order numbers
attached. Without the RENUMBER edge the walk stops dead at the resurvey
boundary, which is exactly where manual reconstruction stalls today.

## Files

| File | What it holds |
|------|---------------|
| `src/model.py` | Bitemporal schema, the two readings, lineage accessors |
| `src/timemachine.py` | Backward walk, grading rule, reliance certificate |
| `src/generate_village.py` | Synthetic village with forty years of history |
| `app.py` | Streamlit UI |
| `tests/` | Seven tests, including that grade C is never certifiable |

## Swapping in real data

`model.Store` expects nothing beyond the two tables in `SCHEMA`. To run against
a real extract, load `parcel_state` from the Jamabandi and Chitha with the
order dates as valid-time and the register entry dates as record-time, and load
`lineage_edge` from settlement records and partition orders. The grading rule
and the UI need no change.
