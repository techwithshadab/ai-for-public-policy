"""Extraction pipeline for scanned land registers in Assamese and Bengali
script, with a published accuracy floor and provenance on every field.

The policy point is the floor. No production-grade recogniser exists for
handwritten Indic registers, so a pipeline that always returns an answer is
lying. This one withholds any field it cannot read confidently and queues it
for a clerk, and every field it does return carries a pointer back to the
register, page and order number a reviewer can check.

The recogniser here is a deterministic stub so the demo runs offline. The
production path is a model from AIKosh or the Bhashini stack under the
IndiaAI Mission, running on state infrastructure, swapped in at `recognise`.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from dataclasses import dataclass, asdict
from typing import Optional

ACCURACY_FLOOR = 0.80


@dataclass
class Field:
    name: str
    value: Optional[str]
    confidence: float
    source_ref: str
    status: str          # "accepted" | "withheld"
    reason: str = ""


@dataclass
class ExtractedRecord:
    register: str
    page: int
    fields: list[Field]

    @property
    def withheld(self) -> list[Field]:
        return [f for f in self.fields if f.status == "withheld"]

    @property
    def accepted(self) -> list[Field]:
        return [f for f in self.fields if f.status == "accepted"]

    @property
    def usable(self) -> bool:
        """A record missing its identifying fields cannot be used at all."""
        names = {f.name for f in self.accepted}
        return {"dag_no", "patta_no"}.issubset(names)


def recognise(image_ref: str, field_name: str, rng: random.Random) -> tuple[str, float]:
    """Stand-in for the recogniser. Returns a value and a confidence.

    Handwritten fields in old registers come back less confidently than
    printed ones, which is the behaviour the floor exists to handle.
    """
    handwritten = {"pattadar", "remarks", "father_name"}
    conf = rng.uniform(0.45, 0.85) if field_name in handwritten else rng.uniform(0.82, 0.99)
    samples = {
        "dag_no": lambda: str(rng.randint(100, 480)),
        "patta_no": lambda: f"P-{rng.randint(200, 760)}",
        "pattadar": lambda: rng.choice(
            ["Bhaben Saikia", "Rupa Das", "Jiten Gogoi", "Mina Pegu", "Nabin Borah"]),
        "father_name": lambda: rng.choice(
            ["Late Hemanta Saikia", "Late Gopal Das", "Late Tarun Gogoi"]),
        "area_bigha": lambda: f"{rng.uniform(0.5, 6):.2f}",
        "classification": lambda: rng.choice(["Rupit", "Faringati", "Basti", "Bari"]),
        "remarks": lambda: rng.choice(
            ["mutation pending", "partition recorded", "", "boundary disputed"]),
    }
    return samples.get(field_name, lambda: "")(), round(conf, 2)


FIELDS = ["dag_no", "patta_no", "pattadar", "father_name", "area_bigha",
          "classification", "remarks"]


def extract_page(register: str, page: int, seed: int = 0) -> ExtractedRecord:
    rng = random.Random(seed)
    fields = []
    for name in FIELDS:
        value, conf = recognise(f"{register}#p{page}", name, rng)
        if conf < ACCURACY_FLOOR:
            fields.append(Field(
                name=name, value=None, confidence=conf,
                source_ref=f"{register}, page {page}",
                status="withheld",
                reason=f"confidence {conf:.2f} below the published floor "
                       f"{ACCURACY_FLOOR:.2f}; queued for manual verification",
            ))
        else:
            fields.append(Field(
                name=name, value=value, confidence=conf,
                source_ref=f"{register}, page {page}", status="accepted",
            ))
    return ExtractedRecord(register=register, page=page, fields=fields)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--register", default="Chitha vol 3, Assamese script, handwritten")
    ap.add_argument("--pages", type=int, default=6)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    records = [extract_page(a.register, p, seed=p) for p in range(1, a.pages + 1)]
    if a.json:
        print(json.dumps([{**asdict(r), "usable": r.usable} for r in records], indent=2))
        return 0

    print("INDIC REGISTER EXTRACTION")
    print("=" * 70)
    print(f"Register : {a.register}")
    print(f"Pages    : {a.pages}      accuracy floor: {ACCURACY_FLOOR:.2f}")
    print()
    total_a = total_w = 0
    for r in records:
        total_a += len(r.accepted)
        total_w += len(r.withheld)
        flag = "usable" if r.usable else "NOT USABLE, identifying field missing"
        print(f"page {r.page}  [{flag}]")
        for f in r.accepted:
            print(f"    {f.name:<16} {str(f.value):<22} conf {f.confidence:.2f}  "
                  f"<- {f.source_ref}")
        for f in r.withheld:
            print(f"    {f.name:<16} {'[withheld]':<22} conf {f.confidence:.2f}  "
                  f"{f.reason}")
        print()
    print("-" * 70)
    print(f"{total_a} fields accepted, {total_w} withheld and queued for a clerk.")
    print("No field was guessed. Every accepted field points back to the page a")
    print("reviewer can check. Swap `recognise` for an AIKosh or Bhashini model")
    print("to run this on real scans, on state infrastructure.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
