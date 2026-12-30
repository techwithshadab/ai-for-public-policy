# 04. Grounded policy QA

Answers questions over a corpus of policy documents using only retrieved
passages, and refuses when the corpus does not support an answer.

```bash
python src/ask.py --calibrate
python src/ask.py "What is the time limit for a certified copy of the Jamabandi?"
python src/ask.py "What is the groundwater extraction limit in Punjab?"   # refuses
```

The corpus in `corpus/` is three short notes on DILRMP 3.0, the Assam Right to
Public Services Act and the DPDP Rules. Drop in any `.txt` files, split by
blank lines into paragraphs.

## The floor is calibrated, not chosen

`--calibrate` scores a set of questions the corpus can answer against a set it
cannot, and reports whether the two separate:

```
lowest score among questions the corpus can answer : 0.117
highest score among questions it cannot            : 0.048
cleanly separated                                  : True
midpoint, i.e. the floor this implies              : 0.083
```

If they do not separate, the corpus cannot support a refusal rule, and the
honest output is to say so rather than to pick a threshold that looks
reasonable. Re-run it whenever the corpus changes.

Retrieval is TF-IDF with a small stemmer, and answers are extractive, so there
is nothing generated and nothing to hallucinate. Point it at a model for
fluent prose and the passages remain the only permitted input.
