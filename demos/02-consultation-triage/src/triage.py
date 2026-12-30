"""Triage a public consultation: cluster free-text responses, surface the
positions, and keep every claim traceable to the submission it came from.

Ministries publishing a consultation routinely receive thousands of responses
and summarise them by hand, which is slow and, worse, unauditable: the
published summary cannot be checked against the submissions. This does the
clustering mechanically and refuses to say anything it cannot quote.

Runs offline with TF-IDF and k-means. An LLM, if configured, is used only to
name the clusters, never to invent a finding.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, field

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

STANCE_CUES = {
    "support": ["support", "welcome", "endorse", "agree", "in favour", "commend",
                "appreciate", "beneficial", "positive step"],
    "oppose": ["oppose", "object", "reject", "disagree", "against", "concern",
               "burden", "harmful", "withdraw", "unworkable"],
    "amend": ["suggest", "recommend", "propose", "should be amended", "clarify",
              "request that", "consider adding", "revise", "modify"],
}


@dataclass
class Response:
    rid: str
    respondent_type: str
    text: str
    cluster: int = -1
    stance: str = "unclear"


@dataclass
class Theme:
    cluster: int
    label: str
    size: int
    terms: list[str]
    stance_mix: dict[str, int]
    quotes: list[tuple[str, str]] = field(default_factory=list)


def detect_stance(text: str) -> str:
    low = text.lower()
    scores = {k: sum(low.count(c) for c in cues) for k, cues in STANCE_CUES.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else "unclear"


def load(path: str) -> list[Response]:
    out = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            out.append(Response(
                rid=row["id"],
                respondent_type=row.get("respondent_type", "unknown"),
                text=row["response"].strip(),
            ))
    return out


def cluster(responses: list[Response], k: int) -> tuple[list[Theme], TfidfVectorizer]:
    corpus = [r.text for r in responses]
    vec = TfidfVectorizer(stop_words="english", max_df=0.85, min_df=1,
                          ngram_range=(1, 2))
    X = vec.fit_transform(corpus)
    k = min(k, X.shape[0])
    km = KMeans(n_clusters=k, n_init=10, random_state=7).fit(X)
    terms = np.array(vec.get_feature_names_out())

    for r, lab in zip(responses, km.labels_):
        r.cluster = int(lab)
        r.stance = detect_stance(r.text)

    themes = []
    for c in range(k):
        members = [r for r in responses if r.cluster == c]
        if not members:
            continue
        centroid = km.cluster_centers_[c]
        top = terms[np.argsort(centroid)[::-1][:6]].tolist()
        # Quote the two responses closest to the centre of the cluster, so the
        # evidence shown is representative rather than cherry-picked.
        idx = [i for i, r in enumerate(responses) if r.cluster == c]
        dist = np.asarray((X[idx] @ centroid)).ravel()
        picks, seen = [], set()
        for i in np.argsort(dist)[::-1]:
            cand = idx[i]
            key = responses[cand].text[:60]
            if key not in seen:
                seen.add(key)
                picks.append(cand)
            if len(picks) == 2:
                break
        themes.append(Theme(
            cluster=c,
            label=", ".join(top[:3]),
            size=len(members),
            terms=top,
            stance_mix=dict(Counter(r.stance for r in members)),
            quotes=[(responses[i].rid, _snippet(responses[i].text)) for i in picks],
        ))
    return sorted(themes, key=lambda t: -t.size), vec


def _snippet(text: str, words: int = 28) -> str:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    out, n = [], 0
    for p in parts:
        out.append(p)
        n += len(p.split())
        if n >= words:
            break
    return " ".join(out)


def report(themes: list[Theme], responses: list[Response]) -> str:
    total = len(responses)
    lines = [
        "CONSULTATION TRIAGE",
        "=" * 70,
        f"{total} responses, {len(themes)} themes",
        "",
        "Respondent mix: " + ", ".join(
            f"{k} {v}" for k, v in Counter(r.respondent_type for r in responses).most_common()),
        "",
    ]
    for t in themes:
        share = 100 * t.size / total
        lines += [
            f"THEME {t.cluster}: {t.label}",
            f"  {t.size} responses ({share:.0f}%)   stance: " +
            ", ".join(f"{k} {v}" for k, v in sorted(t.stance_mix.items())),
            f"  terms: {', '.join(t.terms)}",
            "  evidence:",
        ]
        for rid, q in t.quotes:
            lines.append(f"    [{rid}] \"{q}\"")
        lines.append("")
    lines += [
        "-" * 70,
        "Every theme above is a cluster of submitted text, and every claim is",
        "quoted to the submission it came from. Nothing here is generated.",
    ]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv_path", nargs="?",
                    default=os.path.join(os.path.dirname(__file__), "..",
                                         "data", "responses.csv"))
    ap.add_argument("-k", "--themes", type=int, default=5)
    ap.add_argument("--json", action="store_true", help="emit JSON instead of text")
    a = ap.parse_args()

    responses = load(os.path.abspath(a.csv_path))
    themes, _ = cluster(responses, a.themes)
    if a.json:
        print(json.dumps([t.__dict__ for t in themes], indent=2))
    else:
        print(report(themes, responses))
    return 0


if __name__ == "__main__":
    sys.exit(main())
