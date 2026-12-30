"""Check who actually answered a public consultation against who it affects.

A consultation produces a pile of responses, and the pile gets summarised as
"what stakeholders said". Demo 02 clusters that pile into themes. This asks
the prior question: whose themes are they?

Consultations skew. The people who file a written response to a land records
notification are the ones who can read the notification, have a device, and
know the consultation is open. If one district files a third of the responses
and holds a twentieth of the affected parcels, the themes from that district
will dominate a summary that reports theme size, and the summary will be
read as the view of the state.

So this computes, for each stratum, the share of responses against the share
of the affected population, and flags both directions. Over-representation
inflates a theme. Under-representation means a group's view is missing, and
that is the one worth acting on before the consultation closes.

The honesty rule here is about the denominator. If a stratum appears in the
responses but not in the reference data, the tool refuses to score it rather
than treating the missing denominator as zero or quietly dropping the rows.
A ratio computed against a denominator you do not have is the kind of number
that ends up in a brief.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")

# How far a share can drift before it is worth saying out loud. A stratum at
# 1.5x its population share is noise in a small consultation; at 2x it starts
# to steer a thematic summary. These are reporting thresholds, not findings.
OVER = 2.0
UNDER = 0.5

# Below this many responses, a ratio is arithmetic rather than evidence.
MIN_CELL = 5


def load_responses(path, key):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append(row)
    if not rows:
        return Counter(), []
    if key not in rows[0]:
        raise SystemExit(f"column '{key}' not in {path}; have {list(rows[0])}")
    return Counter(r[key] for r in rows), rows


def load_reference(path, key):
    with open(path, encoding="utf-8") as fh:
        ref = json.load(fh)
    if key not in ref:
        raise SystemExit(
            f"no reference distribution for '{key}'. "
            f"Available: {list(ref)}. Without a denominator this tool "
            f"will not report shares."
        )
    return ref[key]


def analyse(counts, reference):
    """Returns scored strata and, separately, the ones that cannot be scored.
    Keeping them apart matters: a reader who sees only the scored table will
    assume it covers everything."""
    scored, unscorable = [], []

    total_responses = sum(counts.values())
    scorable_total = sum(n for s, n in counts.items() if s in reference)
    pop_total = sum(reference.values())

    for stratum, n in counts.most_common():
        if stratum not in reference:
            unscorable.append({"stratum": stratum, "responses": n})
            continue
        resp_share = n / scorable_total if scorable_total else 0.0
        pop_share = reference[stratum] / pop_total if pop_total else 0.0
        ratio = (resp_share / pop_share) if pop_share else None
        scored.append(
            {
                "stratum": stratum,
                "responses": n,
                "resp_share": resp_share,
                "pop_share": pop_share,
                "ratio": ratio,
                "thin": n < MIN_CELL,
            }
        )

    # Strata in the population that nobody answered from at all. These never
    # show up in a response-driven table, which is exactly why they are lost.
    silent = [s for s in reference if s not in counts]

    return {
        "scored": scored,
        "unscorable": unscorable,
        "silent": silent,
        "total_responses": total_responses,
        "scorable_total": scorable_total,
    }


def report(result, key):
    print(f"CONSULTATION COVERAGE BY {key.upper()}")
    print("=" * 74)
    print(f"{result['total_responses']} responses, "
          f"{result['scorable_total']} of them in strata with a known denominator")
    print()

    header = f"{'stratum':<22}{'resp':>6}{'resp %':>9}{'pop %':>8}{'ratio':>8}  flag"
    print(header)
    print("-" * len(header))
    for row in result["scored"]:
        ratio = row["ratio"]
        if ratio is None:
            flag = "no denominator"
        elif row["thin"]:
            flag = f"only {row['responses']} responses, not reportable"
        elif ratio >= OVER:
            flag = "OVER-REPRESENTED"
        elif ratio <= UNDER:
            flag = "UNDER-REPRESENTED"
        else:
            flag = ""
        rstr = f"{ratio:.2f}x" if ratio is not None else "  -"
        print(
            f"{row['stratum']:<22}{row['responses']:>6}"
            f"{row['resp_share'] * 100:>8.1f}%{row['pop_share'] * 100:>7.1f}%"
            f"{rstr:>8}  {flag}"
        )
    print()

    if result["unscorable"]:
        print("NOT SCORED, no denominator in the reference data:")
        for row in result["unscorable"]:
            print(f"  - {row['stratum']}: {row['responses']} responses")
        print("  These are excluded from every share above. They are not zero,")
        print("  and they are not evidence of anything until the reference")
        print("  data covers them.")
        print()

    if result["silent"]:
        print("NO RESPONSES AT ALL from:")
        for s in result["silent"]:
            print(f"  - {s}")
        print("  A thematic summary of this consultation carries no view from")
        print("  these strata. Outreach here before close, or record the gap")
        print("  in the consultation report.")
        print()

    print("WHAT THIS CONSULTATION CAN SUPPORT")
    reportable = [r for r in result["scored"]
                  if not r["thin"] and r["ratio"] is not None]
    skewed = [r for r in reportable if r["ratio"] >= OVER or r["ratio"] <= UNDER]
    if skewed:
        print("  Theme counts across the whole consultation are not a measure of")
        print("  how widely a view is held: the response base is skewed. Report")
        print("  themes within a stratum, or weight them, and say which you did.")
    else:
        print("  The response base tracks the affected population closely enough")
        print("  that theme counts can be reported as given.")
    if result["silent"] or result["unscorable"]:
        print("  It cannot support any claim about the strata listed above.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--responses", default=os.path.join(DATA, "respondents.csv"))
    ap.add_argument("--reference", default=os.path.join(DATA, "reference.json"))
    ap.add_argument("--by", default="district",
                    help="column to stratify on (district, holding_class)")
    args = ap.parse_args()

    counts, _ = load_responses(args.responses, args.by)
    reference = load_reference(args.reference, args.by)
    report(analyse(counts, reference), args.by)


if __name__ == "__main__":
    main()
