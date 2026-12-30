"""Compare two versions of a government notification and report what actually
changed, separating substantive changes from drafting tidy-ups.

Departments reissue notifications constantly, and the usual way to find out
what moved is to read both versions side by side. This does it clause by
clause and flags the changes that alter an obligation, a time limit, a fee or
a liability, which are the ones a reader needs to see first.
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import sys
from dataclasses import dataclass

# A change touching any of these alters what someone must do, by when, or at
# what cost. Everything else is drafting.
SUBSTANTIVE = {
    "time limit": r"\b\d+\s*(?:working\s*)?(?:day|days|month|months)\b",
    "fee or charge": r"(?:Rs\.?\s?[\d,]+|\bfee\b|\bcharge[sd]?\b|\bfree\b)",
    "obligation": r"\b(?:shall|must|is required to|may not|shall not)\b",
    "discretion": r"\b(?:may|at the discretion of|if satisfied)\b",
    "liability": r"\b(?:liable|liability|indemnif\w+|compensat\w+|cap(?:ped)?)\b",
    "authority": r"\b(?:Designated Public Servant|Appellate Authority|Commissioner|"
                 r"Circle Officer|Director|Secretary)\b",
    "restriction or exclusion": r"\b(?:exclud\w+|prohibit\w+|restrict\w+|bar(?:red)?|"
                                r"shall not|may not|solely|only)\b",
    "reporting duty": r"\b(?:publish\w*|report\w*|scorecard|disclos\w+|audit\w*)\b",
}

# A clause that gains this many content words has gained substance, whatever
# the patterns above happen to catch.
MATERIAL_ADDITION_WORDS = 6


@dataclass
class ClauseChange:
    number: str
    old: str
    new: str
    kinds: list[str]

    @property
    def substantive(self) -> bool:
        return bool(self.kinds)


def split_clauses(text: str) -> dict[str, str]:
    """Split on leading clause numbers such as '4.' or '12.'"""
    parts = re.split(r"\n(?=\s*\d+\.\s)", text.strip())
    out: dict[str, str] = {}
    for p in parts:
        m = re.match(r"\s*(\d+)\.\s*(.*)", p, flags=re.S)
        if m:
            out[m.group(1)] = " ".join(m.group(2).split())
    return out


def classify(old: str, new: str) -> list[str]:
    kinds = []
    for name, pattern in SUBSTANTIVE.items():
        a = set(m.group(0).lower() for m in re.finditer(pattern, old, flags=re.I))
        b = set(m.group(0).lower() for m in re.finditer(pattern, new, flags=re.I))
        if a != b:
            kinds.append(name)
    # Catch-all, so that a clause which simply gains a new requirement is not
    # filed as drafting merely because no keyword happened to change.
    added = len(new.split()) - len(old.split())
    if not kinds and added >= MATERIAL_ADDITION_WORDS:
        kinds.append(f"adds {added} words of new text")
    return kinds


def compare(old_text: str, new_text: str) -> tuple[list[ClauseChange], list[str], list[str]]:
    a, b = split_clauses(old_text), split_clauses(new_text)
    changed = []
    for num in sorted(set(a) & set(b), key=int):
        if a[num] != b[num]:
            changed.append(ClauseChange(num, a[num], b[num], classify(a[num], b[num])))
    inserted = sorted(set(b) - set(a), key=int)
    removed = sorted(set(a) - set(b), key=int)
    return changed, inserted, removed


def word_diff(old: str, new: str) -> str:
    sm = difflib.SequenceMatcher(None, old.split(), new.split())
    out = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            seg = old.split()[i1:i2]
            out.append(" ".join(seg if len(seg) <= 6 else seg[:3] + ["..."] + seg[-3:]))
        elif tag == "delete":
            out.append("[-" + " ".join(old.split()[i1:i2]) + "-]")
        elif tag == "insert":
            out.append("[+" + " ".join(new.split()[j1:j2]) + "+]")
        else:
            out.append("[-" + " ".join(old.split()[i1:i2]) + "-]")
            out.append("[+" + " ".join(new.split()[j1:j2]) + "+]")
    return " ".join(out)


def main() -> int:
    here = os.path.dirname(__file__)
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--old", default=os.path.join(here, "..", "data", "v1.txt"))
    ap.add_argument("--new", default=os.path.join(here, "..", "data", "v2.txt"))
    a = ap.parse_args()

    old_text = open(os.path.abspath(a.old), encoding="utf-8").read()
    new_text = open(os.path.abspath(a.new), encoding="utf-8").read()
    changed, inserted, removed = compare(old_text, new_text)

    subs = [c for c in changed if c.substantive]
    drafting = [c for c in changed if not c.substantive]

    print("NOTIFICATION DIFF")
    print("=" * 74)
    print(f"{len(changed)} clauses amended, {len(inserted)} inserted, "
          f"{len(removed)} removed")
    print(f"{len(subs)} of the amendments change an obligation, a time limit, "
          f"a fee, a discretion,\na liability or an authority. "
          f"{len(drafting)} are drafting only.")
    print()
    if subs:
        print("SUBSTANTIVE")
        print("-" * 74)
        for c in subs:
            print(f"clause {c.number}   [{', '.join(c.kinds)}]")
            print(f"   {word_diff(c.old, c.new)}")
            print()
    if inserted:
        print("INSERTED")
        print("-" * 74)
        for n in inserted:
            print(f"clause {n}")
            print(f"   {split_clauses(new_text)[n]}")
            print()
    if removed:
        print("REMOVED")
        print("-" * 74)
        for n in removed:
            print(f"clause {n}")
            print(f"   {split_clauses(old_text)[n]}")
            print()
    if drafting:
        print("DRAFTING ONLY")
        print("-" * 74)
        print("   clauses " + ", ".join(c.number for c in drafting))
    return 0


if __name__ == "__main__":
    sys.exit(main())
