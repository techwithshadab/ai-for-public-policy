"""Build a deterministic synthetic respondent file with a realistic skew.

Synthetic on purpose. The point of the demo is the arithmetic and the
refusals, and inventing a distribution is safer than publishing real
consultation data or guessing at one.

The skew built in here is the one consultations actually show: the district
with the best connectivity over-responds, the remote and char-area districts
under-respond or go silent, and a handful of responses arrive from a stratum
the reference data does not cover at all.
"""
from __future__ import annotations

import csv
import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SEED = 11

# Shares are invented. Replace with the affected-parcel counts from the
# register before using any of this to describe a real consultation.
REFERENCE = {
    "_fixture": (
        "SYNTHETIC. Every number below is invented for the demo. Replace with "
        "affected-parcel or household counts from the register before use."
    ),
    "district": {
        "Kamrup Metropolitan": 6,
        "Sonitpur": 14,
        "Dhubri": 16,
        "Barpeta": 15,
        "Jorhat": 11,
        "Majuli": 4,
        "Dhemaji": 9,
        "Karbi Anglong": 13,
        "Dima Hasao": 5,
    },
    "holding_class": {
        "marginal": 62,
        "small": 23,
        "semi-medium": 10,
        "medium": 4,
        "large": 1,
    },
}

# How many responses each district actually files, relative to its size.
# Above 1.0 over-responds, below 1.0 under-responds, 0.0 goes silent.
PROPENSITY = {
    "Kamrup Metropolitan": 6.0,
    "Jorhat": 2.2,
    "Sonitpur": 1.0,
    "Barpeta": 0.7,
    "Karbi Anglong": 0.35,
    "Dhubri": 0.30,
    "Majuli": 0.9,
    "Dhemaji": 0.0,
    "Dima Hasao": 0.0,
}

HOLDING_PROPENSITY = {
    "marginal": 0.35,
    "small": 0.9,
    "semi-medium": 2.4,
    "medium": 4.0,
    "large": 6.0,
}

# Strata that turn up in the responses with no denominator behind them. Real
# consultations are full of these: a body that is not a district, a category
# the reference frame never anticipated.
UNCOVERED = [("Guwahati Development Authority area", 7),
             ("outside Assam", 3)]

CHANNELS = ["web form", "email", "post", "camp"]


def build(target=320):
    rng = random.Random(SEED)
    districts = REFERENCE["district"]
    holdings = REFERENCE["holding_class"]

    d_weights = {d: districts[d] * PROPENSITY[d] for d in districts}
    h_weights = {h: holdings[h] * HOLDING_PROPENSITY[h] for h in holdings}

    d_names = [d for d in d_weights if d_weights[d] > 0]
    d_probs = [d_weights[d] for d in d_names]
    h_names = list(h_weights)
    h_probs = [h_weights[h] for h in h_names]

    rows = []
    for i in range(target):
        rows.append(
            {
                "response_id": f"R{i + 1:04d}",
                "district": rng.choices(d_names, weights=d_probs)[0],
                "holding_class": rng.choices(h_names, weights=h_probs)[0],
                "channel": rng.choices(CHANNELS, weights=[62, 20, 6, 12])[0],
            }
        )

    n = len(rows)
    for name, count in UNCOVERED:
        for j in range(count):
            rows.append(
                {
                    "response_id": f"R{n + j + 1:04d}",
                    "district": name,
                    "holding_class": rng.choice(h_names),
                    "channel": "email",
                }
            )
        n += count

    return rows


def main():
    os.makedirs(DATA, exist_ok=True)
    rows = build()
    with open(os.path.join(DATA, "respondents.csv"), "w", newline="",
              encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(DATA, "reference.json"), "w", encoding="utf-8") as fh:
        json.dump(REFERENCE, fh, indent=2)
    print(f"wrote {len(rows)} synthetic responses and the reference frame")


if __name__ == "__main__":
    main()
