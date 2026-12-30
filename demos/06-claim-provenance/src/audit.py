"""Find every number in a policy document and check whether anything backs it.

This exists because of a specific failure. A draft policy brief went through
several rounds of review carrying a nine-line budget table, a fund model with
a failure rate and a claim rate, and a per-circle marginal cost. Every one of
those figures had been generated to fit the argument. None came from a source.
They survived review because they were plausible, internally consistent and
formatted like real numbers.

A language model will hand you a number shaped exactly like the one you need.
The defence is not a better model. It is a gate that refuses to let a figure
into a document unless something outside the document vouches for it.

Run this over a draft and it reports, for every quantitative claim, whether a
citation marker sits near it and whether that marker resolves to a real entry
in the sources file. It exits non-zero when anything is unsourced, so it can
sit in CI and fail a pull request the way a failing test does.

What it does not do: judge whether the source actually supports the number.
A human still reads the source. This catches the figure that nobody ever
looked up, which is the common case and the one that embarrasses you.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")

# A marker looks like [S3] or [S12] and points at an entry in sources.json.
MARKER = re.compile(r"\[([A-Z]{1,3}\d{1,3})\]")

# Numbers that carry policy weight. Bare ordinals, clause numbers, years on
# their own and section references are not claims, so they are filtered below.
QUANTITY = re.compile(
    r"""(?<![\w.])(?:
        (?:Rs\.?\s?|₹\s?)[\d,]+(?:\.\d+)?\s*(?:crore|lakh|billion|million|thousand)?
      | [\d,]+(?:\.\d+)?\s*(?:per\s?cent|percent|%)
      | [\d,]+(?:\.\d+)?\s*(?:crore|lakh|billion|million)
      | [\d,]+(?:\.\d+)?\s*(?:hectares|hectare|bighas|bigha|acres|acre|sq\.?\s?km|km)
      | [\d,]+(?:\.\d+)?\s*(?:working\s+)?(?:days|day|months|month|years|year)
      | [\d,]{2,}(?:\.\d+)?
    )""",
    re.VERBOSE | re.IGNORECASE,
)

# Contexts where a number is structural rather than evidential.
STRUCTURAL = re.compile(
    r"\b(?:section|clause|rule|para(?:graph)?|article|schedule|chapter|annexure|"
    r"table|figure|step|phase|tier|page|note)\s*$",
    re.IGNORECASE,
)

# A year standing alone is a date, not a statistic. A year attached to a
# quantity has already been captured by one of the branches above.
BARE_YEAR = re.compile(r"^(?:1[89]|20)\d{2}$")


@dataclass
class Claim:
    line_no: int
    sentence: str
    quantity: str
    markers: list = field(default_factory=list)
    status: str = "UNSOURCED"
    note: str = ""


def load_sources(path):
    """Read the sources register. Each entry needs an id, a title and where it
    came from. A retrieved date is required for anything on the web, because a
    page that moved is a source you no longer have."""
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    out = {}
    for entry in raw:
        sid = entry.get("id")
        if not sid:
            continue
        out[sid] = entry
    return out


def paragraphs(text):
    """Join wrapped lines back into paragraphs, keeping the line number each
    character came from. Markdown hard-wraps prose, and a citation marker
    usually sits at the end of the sentence, which is often a different line
    from the figure it supports. Auditing line by line would call those
    figures unsourced and bury the real failures in false positives."""
    blocks = []
    buf, line_map = [], []
    for line_no, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            if buf:
                blocks.append(("".join(buf), list(line_map)))
                buf, line_map = [], []
            continue
        chunk = stripped + " "
        buf.append(chunk)
        line_map.extend([line_no] * len(chunk))
    if buf:
        blocks.append(("".join(buf), list(line_map)))
    return blocks


def split_sentences(block):
    """Crude but adequate. Government prose uses full stops inside section
    references ('s. 4(1).') often enough that a sentence splitter trained on
    news text does worse than this. Returns each sentence with its offset in
    the block, so a claim can be traced back to its line."""
    out, pos = [], 0
    for part in re.split(r"(?<=[.;])\s+(?=[A-Z(])", block):
        start = block.index(part, pos)
        pos = start + len(part)
        if part.strip():
            out.append((part.strip(), start))
    return out


def is_claim(quantity, preceding):
    """Filter out numbers that are not evidential claims."""
    bare = quantity.strip().replace(",", "")
    if BARE_YEAR.match(bare):
        return False
    if STRUCTURAL.search(preceding):
        return False
    return True


def extract(text):
    """Pull every quantitative claim out of the document, with the sentence it
    sits in and any citation markers in that sentence."""
    claims = []
    for block, line_map in paragraphs(text):
        for sentence, offset in split_sentences(block):
            markers = MARKER.findall(sentence)
            for match in QUANTITY.finditer(sentence):
                preceding = sentence[: match.start()]
                quantity = match.group(0).strip().rstrip(".,;:")
                if not is_claim(quantity, preceding):
                    continue
                idx = min(offset + match.start(), len(line_map) - 1)
                claims.append(
                    Claim(
                        line_no=line_map[idx] if line_map else 0,
                        sentence=sentence,
                        quantity=quantity,
                        markers=list(markers),
                    )
                )
    return claims


def adjudicate(claims, sources):
    """Decide each claim's status. Three outcomes, and the middle one matters
    most: a marker that points nowhere is worse than no marker at all, because
    it looks sourced to a reader skimming the draft."""
    for claim in claims:
        if not claim.markers:
            claim.status = "UNSOURCED"
            claim.note = "no citation marker in this sentence"
            continue
        missing = [m for m in claim.markers if m not in sources]
        if missing:
            claim.status = "BROKEN"
            claim.note = "marker not in sources register: " + ", ".join(missing)
            continue
        stale = [
            m for m in claim.markers
            if sources[m].get("url") and not sources[m].get("retrieved")
        ]
        if stale:
            claim.status = "BROKEN"
            claim.note = "web source with no retrieved date: " + ", ".join(stale)
            continue
        claim.status = "SOURCED"
        claim.note = "; ".join(sources[m]["title"] for m in claim.markers)
    return claims


def report(claims, show_all):
    counts = {"SOURCED": 0, "UNSOURCED": 0, "BROKEN": 0}
    for claim in claims:
        counts[claim.status] += 1

    print("CLAIM PROVENANCE AUDIT")
    print("=" * 74)
    print(
        f"{len(claims)} quantitative claims  |  "
        f"{counts['SOURCED']} sourced  |  "
        f"{counts['UNSOURCED']} unsourced  |  "
        f"{counts['BROKEN']} broken citation"
    )
    print()

    shown = 0
    for claim in claims:
        if claim.status == "SOURCED" and not show_all:
            continue
        shown += 1
        flag = {"UNSOURCED": "UNSOURCED", "BROKEN": "BROKEN   ", "SOURCED": "ok       "}
        print(f"  [{flag[claim.status]}] line {claim.line_no}: {claim.quantity}")
        snippet = claim.sentence
        if len(snippet) > 150:
            snippet = snippet[:147] + "..."
        print(f"      {snippet}")
        print(f"      -> {claim.note}")
        print()

    if shown == 0:
        print("  Every quantitative claim resolves to a source in the register.")
        print()

    failing = counts["UNSOURCED"] + counts["BROKEN"]
    if failing:
        print(f"FAIL: {failing} claim(s) cannot be traced to a source.")
        print("Remove the figure, or add the source and cite it. Do not round it")
        print("until it looks less precise and leave it in.")
    else:
        print("PASS: every figure in this draft is traceable.")
    return failing


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--doc", default=os.path.join(DATA, "draft_brief.md"))
    ap.add_argument("--sources", default=os.path.join(DATA, "sources.json"))
    ap.add_argument("--all", action="store_true",
                    help="also list the claims that pass")
    args = ap.parse_args()

    with open(args.doc, encoding="utf-8") as fh:
        text = fh.read()
    sources = load_sources(args.sources)
    claims = adjudicate(extract(text), sources)
    failing = report(claims, args.all)
    sys.exit(1 if failing else 0)


if __name__ == "__main__":
    main()
