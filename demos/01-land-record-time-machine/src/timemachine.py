"""Walk a parcel backwards through time, across resurvey boundaries, and say
how far the answer can be trusted.

The grade is the point. A rebuilt view without a stated reliability is no use
to a bank or a court, because neither can tell which parts of it are solid.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from model import OPEN_END, Store

# A field extracted below this confidence is withheld rather than guessed.
ACCURACY_FLOOR = 0.80


@dataclass
class ChainStep:
    """One hop backwards through the lineage graph."""
    edge_type: str
    event_date: str
    from_dag: Optional[str]
    from_epoch: Optional[str]
    to_dag: Optional[str]
    to_epoch: Optional[str]
    order_no: Optional[str]
    order_date: Optional[str]
    authority: Optional[str]
    source_ref: Optional[str]
    inferred: bool

    @property
    def has_order(self) -> bool:
        return bool(self.order_no and self.order_date)

    def describe(self) -> str:
        verb = {
            "RENUMBER": "renumbered from",
            "SPLIT": "split out of",
            "MERGE": "merged from",
            "CORRECT": "corrected from",
            "EXTINGUISH": "lost to erosion from",
            "RESTORE": "re-formed from",
        }.get(self.edge_type, self.edge_type.lower())
        src = f"dag {self.from_dag} ({self.from_epoch})" if self.from_dag else "no predecessor"
        auth = f", {self.authority}" if self.authority else ""
        if self.has_order:
            prov = f"order {self.order_no} dated {self.order_date}{auth}"
        elif self.inferred:
            prov = "inferred, no order traced"
        else:
            prov = "register entry, no retrievable order"
        return f"{self.event_date}: {verb} {src} ({prov})"


@dataclass
class Rebuilt:
    """The answer the Time Machine gives, with its own reliability attached."""
    village: str
    query_dag: str
    query_epoch: str
    as_on: str
    resolved_dag: Optional[str]
    resolved_epoch: Optional[str]
    as_registered: list = field(default_factory=list)
    as_believed: list = field(default_factory=list)
    chain: list[ChainStep] = field(default_factory=list)
    grade: str = "C"
    grade_reasons: list[str] = field(default_factory=list)
    withheld_fields: list[str] = field(default_factory=list)

    @property
    def certifiable(self) -> bool:
        return self.grade in ("A", "B")


class TimeMachine:
    def __init__(self, store: Store):
        self.store = store

    # ---------- walking ----------

    def walk_back(self, village: str, dag: str, epoch: str, to_date: str,
                  max_hops: int = 25) -> tuple[str, str, list[ChainStep]]:
        """Follow lineage edges backwards until we are at or before to_date.

        This is the step that manual reconstruction cannot do: the mapping
        from a post-resurvey dag number to its predecessor exists only in the
        settlement record, and nowhere is it linked to the current register.
        """
        cur_dag, cur_epoch = dag, epoch
        chain: list[ChainStep] = []
        for _ in range(max_hops):
            parents = self.store.parents_of(village, cur_dag, cur_epoch)
            # Only step back through events that happened after the date we want.
            candidates = [p for p in parents if p["event_date"] > to_date]
            if not candidates:
                break
            p = max(candidates, key=lambda r: r["event_date"])
            chain.append(ChainStep(
                edge_type=p["edge_type"], event_date=p["event_date"],
                from_dag=p["from_dag"], from_epoch=p["from_epoch"],
                to_dag=p["to_dag"], to_epoch=p["to_epoch"],
                order_no=p["order_no"], order_date=p["order_date"],
                authority=p["authority"], source_ref=p["source_ref"],
                inferred=bool(p["inferred"]),
            ))
            if not p["from_dag"]:
                break
            cur_dag, cur_epoch = p["from_dag"], p["from_epoch"]
        return cur_dag, cur_epoch, chain

    # ---------- grading ----------

    def grade_chain(self, chain: list[ChainStep], states) -> tuple[str, list[str]]:
        """A, B or C, by a rule an auditor could apply without our help.

        A  every transition is backed by an order with a number and a date,
           and nothing in the chain was inferred
        B  the chain is complete, but a transition rests on a register entry
           with no retrievable order
        C  a transition was inferred, or an extracted field fell below the
           published accuracy floor
        """
        reasons: list[str] = []
        inferred = [s for s in chain if s.inferred]
        no_order = [s for s in chain if not s.has_order and not s.inferred]
        low_conf = [s for s in states
                    if s["extract_confidence"] is not None
                    and s["extract_confidence"] < ACCURACY_FLOOR]
        inferred_states = [s for s in states if s["inferred"]]

        if not states:
            reasons.append("no register entry found for this parcel on this date")
            return "C", reasons
        if inferred or inferred_states:
            n = len(inferred) + len(inferred_states)
            reasons.append(f"{n} link(s) inferred with no order traced")
            return "C", reasons
        if low_conf:
            reasons.append(
                f"{len(low_conf)} extracted field(s) below the {ACCURACY_FLOOR:.2f} accuracy floor")
            return "C", reasons
        states_no_order = [s for s in states if not (s["order_no"] and s["order_date"])]
        if no_order or states_no_order:
            for s in states_no_order:
                reasons.append(
                    f"the entry effective {s['valid_from']} rests on a register entry "
                    "with no retrievable order")
            for s in no_order:
                reasons.append(
                    f"{s.event_date} {s.edge_type.lower()} rests on a register entry "
                    "with no retrievable order")
            return "B", reasons
        reasons.append(
            f"every one of {len(chain)} transition(s) is backed by a numbered, dated order"
            if chain else "no intervening transitions; the entry stands as first recorded")
        return "A", reasons

    # ---------- the public call ----------

    def rebuild(self, village: str, dag: str, epoch: str, as_on: str) -> Rebuilt:
        resolved_dag, resolved_epoch, chain = self.walk_back(village, dag, epoch, as_on)
        registered = self.store.as_registered(village, resolved_dag, resolved_epoch, as_on)
        believed = self.store.as_believed(village, resolved_dag, resolved_epoch, as_on)
        grade, reasons = self.grade_chain(chain, believed or registered)

        withheld = []
        for s in (believed or registered):
            if s["extract_confidence"] is not None and s["extract_confidence"] < ACCURACY_FLOOR:
                withheld.append(
                    f"dag {s['dag_no']}: pattadar name withheld, confidence "
                    f"{s['extract_confidence']:.2f} below floor")

        return Rebuilt(
            village=village, query_dag=dag, query_epoch=epoch, as_on=as_on,
            resolved_dag=resolved_dag, resolved_epoch=resolved_epoch,
            as_registered=registered, as_believed=believed, chain=chain,
            grade=grade, grade_reasons=reasons, withheld_fields=withheld,
        )

    # ---------- the certificate ----------

    def certificate(self, r: Rebuilt) -> str:
        """A reliance certificate: what the register held, and how far it can
        be trusted. Expressly not a certificate of title."""
        lines = [
            "RELIANCE CERTIFICATE (DEMONSTRATION ONLY)",
            "=" * 64,
            f"Village            : {r.village}",
            f"Parcel queried     : dag {r.query_dag} (survey epoch {r.query_epoch})",
            f"Position as on     : {r.as_on}",
            f"Resolved to        : dag {r.resolved_dag} (survey epoch {r.resolved_epoch})",
            "",
            f"RELIABILITY GRADE  : {r.grade}",
        ]
        for reason in r.grade_reasons:
            lines.append(f"                     - {reason}")
        lines.append("")
        if r.as_believed:
            lines.append("THE REGISTER HELD")
            for s in r.as_believed:
                name = s["pattadar"]
                if s["extract_confidence"] is not None and s["extract_confidence"] < ACCURACY_FLOOR:
                    name = "[withheld: below accuracy floor]"
                lines.append(
                    f"  patta {s['patta_no']} | {name} | {s['area_bigha']} bigha "
                    f"| {s['classification']}")
                lines.append(
                    f"    effective {s['valid_from']} to {s['valid_to']}; "
                    f"recorded {s['record_from']}; source {s['source_ref']}")
        else:
            lines.append("THE REGISTER HELD: no entry found for this parcel on this date.")
        lines.append("")
        lines.append("CHAIN OF EVENTS SINCE THAT DATE")
        if r.chain:
            for step in reversed(r.chain):
                lines.append(f"  {step.describe()}")
        else:
            lines.append("  none recorded")
        if r.withheld_fields:
            lines.append("")
            lines.append("WITHHELD")
            for w in r.withheld_fields:
                lines.append(f"  {w}")
        lines += [
            "",
            "-" * 64,
            "This states what the register recorded, and when. It warrants the",
            "fidelity of the record only. It is NOT a certificate of title and",
            "carries no guarantee that the right it describes is good.",
        ]
        if not r.certifiable:
            lines.append("")
            lines.append("GRADE C: INDICATIVE ONLY. NOT ISSUABLE AS A CERTIFICATE.")
        return "\n".join(lines)
