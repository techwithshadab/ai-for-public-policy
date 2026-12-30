"""Decide whether an applicant meets a scheme's criteria, and say which rule
decided it.

Most eligibility errors at the counter are not disputes about the rules. They
are a clerk, or a chatbot, treating an unknown as a no. The applicant has not
been refused on the merits; they have been refused because a field was blank,
and nobody tells them which one.

So this engine has three answers, not two. ELIGIBLE and NOT ELIGIBLE both
carry the clause that decided, because an applicant who is refused is entitled
to know the rule and appeal it. The third answer, CANNOT DETERMINE, names the
missing fields and says what would settle it. A missing field never silently
becomes a refusal.

The rules live in a JSON file, not in this code. That is the point: a scheme's
criteria change by notification, and a notification should be a data edit that
a revenue officer can check, not a code change that only a developer can make.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")

ELIGIBLE = "ELIGIBLE"
NOT_ELIGIBLE = "NOT ELIGIBLE"
UNDETERMINED = "CANNOT DETERMINE"


def op_lte(a, b):
    return a <= b


def op_gte(a, b):
    return a >= b


def op_lt(a, b):
    return a < b


def op_gt(a, b):
    return a > b


def op_eq(a, b):
    return a == b


def op_ne(a, b):
    return a != b


def op_in(a, b):
    return a in b


def op_not_in(a, b):
    return a not in b


OPS = {
    "<=": op_lte, ">=": op_gte, "<": op_lt, ">": op_gt,
    "==": op_eq, "!=": op_ne, "in": op_in, "not_in": op_not_in,
}

READABLE = {
    "<=": "must be at most", ">=": "must be at least",
    "<": "must be under", ">": "must be over",
    "==": "must equal", "!=": "must not equal",
    "in": "must be one of", "not_in": "must not be one of",
}


@dataclass
class Finding:
    criterion_id: str
    label: str
    outcome: str          # "met", "failed", "unknown"
    detail: str
    legal_ref: str


@dataclass
class Decision:
    status: str
    findings: list = field(default_factory=list)
    missing: list = field(default_factory=list)

    @property
    def deciding(self):
        """The finding a refusal rests on. An applicant appealing needs one
        clause to argue with, not a list of everything checked."""
        for f in self.findings:
            if f.outcome == "failed":
                return f
        return None


def evaluate(scheme, profile):
    """Check every criterion. Deliberately does not stop at the first failure:
    an applicant told only the first reason will fix it, come back, and be
    refused again for the second. Tell them everything now."""
    findings = []
    missing = []

    for crit in scheme["criteria"]:
        cid = crit["id"]
        fieldname = crit["field"]
        op = crit["operator"]
        expected = crit["value"]
        legal_ref = crit.get("legal_ref", "(no clause recorded)")
        label = crit.get("label", fieldname)

        if fieldname not in profile or profile[fieldname] is None:
            missing.append(
                {
                    "field": fieldname,
                    "label": label,
                    "evidence": crit.get("evidence", "not specified"),
                }
            )
            findings.append(
                Finding(cid, label, "unknown",
                        f"'{fieldname}' was not supplied", legal_ref)
            )
            continue

        actual = profile[fieldname]
        try:
            passed = OPS[op](actual, expected)
        except TypeError:
            # A string where a number belongs is a data error, not a refusal.
            missing.append(
                {
                    "field": fieldname,
                    "label": label,
                    "evidence": f"supplied as {type(actual).__name__}, "
                                f"cannot compare with {expected!r}",
                }
            )
            findings.append(
                Finding(cid, label, "unknown",
                        f"'{fieldname}' is the wrong type to compare", legal_ref)
            )
            continue

        phrase = f"{label} {READABLE[op]} {expected}; supplied {actual}"
        findings.append(
            Finding(cid, label, "met" if passed else "failed", phrase, legal_ref)
        )

    if missing:
        # Unknown beats failure. An applicant who looks ineligible on the
        # fields we do have may still qualify once the blanks are filled, and
        # refusing now denies them the chance to supply them.
        status = UNDETERMINED
    elif any(f.outcome == "failed" for f in findings):
        status = NOT_ELIGIBLE
    else:
        status = ELIGIBLE

    return Decision(status=status, findings=findings, missing=missing)


def explain(decision, scheme, profile):
    out = []
    out.append(f"SCHEME: {scheme['name']}")
    out.append(f"SOURCE: {scheme.get('source', '(not recorded)')}")
    out.append("=" * 74)
    out.append(f"DECISION: {decision.status}")
    out.append("")

    if decision.status == UNDETERMINED:
        out.append("  Not a refusal. The following could not be checked:")
        for m in decision.missing:
            out.append(f"    - {m['label']} ({m['field']})")
            out.append(f"      supply: {m['evidence']}")
        out.append("")
        settled = [f for f in decision.findings if f.outcome == "failed"]
        if settled:
            out.append("  Note: on the fields supplied, these already fail. Filling")
            out.append("  the blanks above will not by itself make the applicant")
            out.append("  eligible.")
            for f in settled:
                out.append(f"    - {f.detail}  [{f.legal_ref}]")
            out.append("")

    elif decision.status == NOT_ELIGIBLE:
        failed = [f for f in decision.findings if f.outcome == "failed"]
        out.append(f"  Refused on {len(failed)} criterion/criteria:")
        for f in failed:
            out.append(f"    - {f.detail}")
            out.append(f"      clause: {f.legal_ref}")
        out.append("")
        out.append("  The applicant may appeal against any clause above.")
        out.append("")

    else:
        out.append("  Every criterion is met:")
        for f in decision.findings:
            out.append(f"    - {f.detail}  [{f.legal_ref}]")
        out.append("")

    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scheme", default=os.path.join(DATA, "scheme.json"))
    ap.add_argument("--applicants", default=os.path.join(DATA, "applicants.json"))
    ap.add_argument("--only", help="run a single applicant by id")
    args = ap.parse_args()

    with open(args.scheme, encoding="utf-8") as fh:
        scheme = json.load(fh)
    with open(args.applicants, encoding="utf-8") as fh:
        applicants = json.load(fh)

    for app in applicants:
        if args.only and app.get("id") != args.only:
            continue
        print(f"\n--- applicant {app.get('id')} : {app.get('note', '')} ---")
        decision = evaluate(scheme, app)
        print(explain(decision, scheme, app))


if __name__ == "__main__":
    main()
