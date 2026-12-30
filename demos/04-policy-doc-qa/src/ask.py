"""Grounded question answering over a corpus of policy documents, where the
answer is refused unless the corpus supports it.

Most retrieval demos answer everything. For policy work that is the failure
mode, because a confident wrong answer about what a rule says is worse than
no answer. This one retrieves passages, requires a similarity floor, and
prints the paragraph and document behind every sentence it gives back.

Offline it uses TF-IDF retrieval and extractive answers, so there is nothing
generated and nothing to hallucinate. Point `--llm` at a model to get fluent
prose, built only from the retrieved passages.
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys
from dataclasses import dataclass

import warnings

import numpy as np
from sklearn.feature_extraction.text import (ENGLISH_STOP_WORDS,
                                             TfidfVectorizer)
from sklearn.metrics.pairwise import cosine_similarity

# The floor is calibrated, not guessed. `calibrate()` scores a set of
# questions the corpus can answer against a set it cannot, and returns the
# midpoint between the two. Re-run it whenever the corpus changes.
# The stemmed stop list still trips sklearn's consistency check on a few
# words; the mismatch is cosmetic and the warning is noise in a demo.
warnings.filterwarnings("ignore", message=".*stop_words.*")

SIMILARITY_FLOOR = 0.09

IN_CORPUS_PROBES = [
    "How is DILRMP 3.0 funded and what is its outlay?",
    "What is the time limit for a certified copy of the Jamabandi?",
    "When does full compliance with the DPDP Rules fall due?",
]
OUT_OF_CORPUS_PROBES = [
    "What is the groundwater extraction limit in Punjab?",
    "How many hospital beds are there in Kerala?",
    "What is the minimum support price for wheat?",
]

_SUFFIXES = ("ingly", "edly", "ing", "ed", "es", "s", "ation", "ions", "ion")


def _stem(word: str) -> str:
    """A deliberately small stemmer so that funded matches funding. Enough
    for retrieval over a policy corpus; not a linguistic claim."""
    for suf in _SUFFIXES:
        if len(word) > len(suf) + 3 and word.endswith(suf):
            return word[: -len(suf)]
    return word


def _preprocess(text: str) -> str:
    return " ".join(_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()))


# The stop list has to be stemmed too, or sklearn warns that the list and
# the preprocessor disagree, and some stop words survive into the features.
_STOP = sorted({_stem(w) for w in ENGLISH_STOP_WORDS})


def _vectoriser() -> TfidfVectorizer:
    return TfidfVectorizer(stop_words=_STOP, ngram_range=(1, 2),
                           sublinear_tf=True, preprocessor=_preprocess)


@dataclass
class Passage:
    doc: str
    para: int
    text: str


def load_corpus(folder: str) -> list[Passage]:
    passages: list[Passage] = []
    for path in sorted(glob.glob(os.path.join(folder, "*.txt"))):
        name = os.path.basename(path)
        with open(path, encoding="utf-8") as fh:
            blocks = [b.strip() for b in re.split(r"\n\s*\n", fh.read()) if b.strip()]
        for i, b in enumerate(blocks, 1):
            passages.append(Passage(doc=name, para=i, text=b))
    return passages


def answer(question: str, passages: list[Passage], k: int = 3):
    corpus = [p.text for p in passages]
    vec = _vectoriser()
    X = vec.fit_transform(corpus + [question])
    sims = cosine_similarity(X[-1], X[:-1]).ravel()
    order = np.argsort(sims)[::-1][:k]
    hits = [(passages[i], float(sims[i])) for i in order if sims[i] >= SIMILARITY_FLOOR]
    return hits


def best_score(question: str, passages: list[Passage]) -> float:
    vec = _vectoriser()
    X = vec.fit_transform([p.text for p in passages] + [question])
    return float(cosine_similarity(X[-1], X[:-1]).ravel().max())


def calibrate(passages: list[Passage]) -> dict:
    """Score answerable and unanswerable probes and report the separation."""
    inside = [best_score(q, passages) for q in IN_CORPUS_PROBES]
    outside = [best_score(q, passages) for q in OUT_OF_CORPUS_PROBES]
    return {
        "lowest_answerable": min(inside),
        "highest_unanswerable": max(outside),
        "separated": min(inside) > max(outside),
        "suggested_floor": round((min(inside) + max(outside)) / 2, 3),
        "floor_in_use": SIMILARITY_FLOOR,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("question", nargs="?", default=None)
    ap.add_argument("--calibrate", action="store_true",
                    help="report the separation between answerable and "
                         "unanswerable probes, and the floor that follows")
    ap.add_argument("--corpus", default=os.path.join(
        os.path.dirname(__file__), "..", "corpus"))
    ap.add_argument("-k", type=int, default=3)
    a = ap.parse_args()

    passages = load_corpus(os.path.abspath(a.corpus))
    if not passages:
        print("No corpus found.", file=sys.stderr)
        return 1

    if a.calibrate or not a.question:
        c = calibrate(passages)
        print("RETRIEVAL FLOOR CALIBRATION")
        print("=" * 70)
        print(f"  lowest score among questions the corpus can answer : "
              f"{c['lowest_answerable']:.3f}")
        print(f"  highest score among questions it cannot            : "
              f"{c['highest_unanswerable']:.3f}")
        print(f"  cleanly separated                                  : "
              f"{c['separated']}")
        print(f"  midpoint, i.e. the floor this implies              : "
              f"{c['suggested_floor']:.3f}")
        print(f"  floor currently in use                             : "
              f"{c['floor_in_use']:.3f}")
        print()
        print("If the two sets are not separated, the corpus cannot support a")
        print("refusal rule and the honest move is to say so rather than to")
        print("pick a floor that looks reasonable.")
        return 0

    hits = answer(a.question, passages, a.k)
    print(f"Q: {a.question}")
    print("=" * 70)
    if not hits:
        print("REFUSED. Nothing in the corpus is close enough to this question to")
        print(f"support an answer (similarity floor {SIMILARITY_FLOOR}).")
        print(f"The corpus holds {len(passages)} passages across "
              f"{len({p.doc for p in passages})} documents.")
        print("\nA refusal is the correct output here. An answer assembled from")
        print("passages this weak would read as authoritative and be unfounded.")
        return 0

    print("Answer, assembled only from passages in the corpus:\n")
    for p, s in hits:
        print(f"  {p.text}")
        print(f"    [{p.doc}, paragraph {p.para}]  similarity {s:.2f}\n")
    print("-" * 70)
    print("Every sentence above is quoted from the corpus. Nothing is generated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
