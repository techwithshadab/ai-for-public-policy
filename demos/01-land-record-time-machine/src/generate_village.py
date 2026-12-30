"""Build a synthetic Assam village with forty years of record history.

No real land record is used or reproduced here. Names, dags and orders are
invented. The point is to reproduce the *shapes* that make past-date queries
hard in a real register:

  - partitions that fork one dag into several
  - a resurvey that renumbers every dag in the village at once
  - erosion that extinguishes a parcel outright
  - corrections recorded years after the event they correct
  - entries whose order was never traced, which can only be graded B
  - fields recovered from a scanned register below the accuracy floor
"""
from __future__ import annotations

import random
from datetime import date

from model import OPEN_END, LineageEdge, ParcelState, Store

VILLAGE = "MAJULI-DEMO-001"
EPOCH_OLD = "1965"
EPOCH_NEW = "2027"

FIRST_NAMES = ["Bhaben", "Nabin", "Rupa", "Jiten", "Mina", "Dibya", "Pranab",
               "Anjali", "Hemanta", "Sewali", "Gopal", "Rekha", "Tarun", "Nilima"]
SURNAMES = ["Saikia", "Borah", "Das", "Hazarika", "Gogoi", "Bora", "Kalita",
            "Rajbongshi", "Pegu", "Doley"]
CLASSES = ["Rupit", "Faringati", "Basti", "Bari"]


def _name(rng: random.Random) -> str:
    return f"{rng.choice(FIRST_NAMES)} {rng.choice(SURNAMES)}"


def build(path: str = ":memory:", seed: int = 7, n_parcels: int = 40) -> Store:
    rng = random.Random(seed)
    store = Store(path)

    order_seq = {"n": 1000}

    def order(prefix: str) -> str:
        order_seq["n"] += 1
        return f"{prefix}/{order_seq['n']}"

    # ---- 1. original settlement, recorded 1996 when the register was opened ----
    live: dict[str, dict] = {}
    for i in range(1, n_parcels + 1):
        dag = str(100 + i)
        holder = _name(rng)
        area = round(rng.uniform(0.5, 6.0), 2)
        sid = store.add_state(ParcelState(
            village_code=VILLAGE, dag_no=dag, epoch=EPOCH_OLD,
            patta_no=f"P-{200 + i}", pattadar=holder,
            area_bigha=area, classification=rng.choice(CLASSES),
            valid_from="1996-01-01", valid_to=OPEN_END,
            record_from="1996-01-01", record_to=OPEN_END,
            order_no=order("SET"), order_date="1996-01-01",
            authority="Settlement Officer",
            source_ref=f"Jamabandi vol 1 p {i}",
        ))
        live[dag] = {"id": sid, "holder": holder, "area": area, "epoch": EPOCH_OLD}

    # ---- 2. forty years of ordinary events ----
    # Inheritance and sale mutations. Each closes the previous row in both
    # axes and opens a new one, so the old entry stays readable for ever.
    for year in range(1999, 2026, 2):
        pool = [d for d in live if d != "112"]
        for dag in rng.sample(pool, k=max(1, n_parcels // 8)):
            cur = live[dag]
            kind = rng.choice(["inheritance", "sale"])
            eff = f"{year}-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}"
            # Registers lag. A mutation reaches the page months later.
            rec = f"{year + (1 if rng.random() < 0.35 else 0)}-{rng.randint(1,12):02d}-15"
            if rec < eff:
                rec = eff
            new_holder = _name(rng)

            # Roughly one entry in six was never matched to a retrievable
            # order. Those can be reported, but only ever graded B.
            traced = rng.random() > 0.16
            store.close_valid(cur["id"], eff)
            sid = store.add_state(ParcelState(
                village_code=VILLAGE, dag_no=dag, epoch=cur["epoch"],
                patta_no=f"P-{200 + int(dag) - 100}", pattadar=new_holder,
                area_bigha=cur["area"], classification=rng.choice(CLASSES),
                valid_from=eff, valid_to=OPEN_END,
                record_from=rec, record_to=OPEN_END,
                order_no=order("MUT") if traced else None,
                order_date=eff if traced else None,
                authority="Circle Officer" if traced else None,
                source_ref=f"Mutation register {year}",
            ))
            live[dag] = {"id": sid, "holder": new_holder,
                         "area": cur["area"], "epoch": cur["epoch"]}

    # ---- 3. the worked example from the policy brief ----
    # Dag 112 is partitioned in 2009 into 112/1 and 112/2 by order of the
    # Circle Officer. Both are renumbered by the 2027 resurvey. The
    # Brahmaputra takes one of them in 2031.
    parent = "112"
    if parent in live:
        p = live[parent]
        # one inheritance mutation first, so the chain has more than one hop
        inh_eff, inh_rec, inh_o = "2003-02-11", "2003-09-04", order("MUT")
        heir = _name(rng)
        store.close_valid(p["id"], inh_eff)
        p_id = store.add_state(ParcelState(
            village_code=VILLAGE, dag_no=parent, epoch=EPOCH_OLD,
            patta_no="P-212", pattadar=heir, area_bigha=p["area"],
            classification="Rupit",
            valid_from=inh_eff, valid_to=OPEN_END,
            record_from=inh_rec, record_to=OPEN_END,
            order_no=inh_o, order_date=inh_eff, authority="Circle Officer",
            source_ref="Mutation register 2003 p 17",
        ))
        p = {"id": p_id, "holder": heir, "area": p["area"], "epoch": EPOCH_OLD}
        live[parent] = p
        eff, rec = "2009-06-18", "2009-11-02"
        po = order("PART")
        store.close_valid(p["id"], eff)
        for idx, frac in ((1, 0.55), (2, 0.45)):
            child = f"{parent}/{idx}"
            holder = _name(rng)
            sid = store.add_state(ParcelState(
                village_code=VILLAGE, dag_no=child, epoch=EPOCH_OLD,
                patta_no=f"P-{312 + idx}", pattadar=holder,
                area_bigha=round(p["area"] * frac, 2),
                classification="Rupit",
                valid_from=eff, valid_to=OPEN_END,
                record_from=rec, record_to=OPEN_END,
                order_no=po, order_date=eff, authority="Circle Officer",
                source_ref="Partition order register 2009 p 41",
            ))
            store.add_edge(LineageEdge(
                village_code=VILLAGE, edge_type="SPLIT", event_date=eff,
                from_dag=parent, from_epoch=EPOCH_OLD,
                to_dag=child, to_epoch=EPOCH_OLD,
                order_no=po, order_date=eff, authority="Circle Officer",
                source_ref="Partition order register 2009 p 41",
            ))
            live[child] = {"id": sid, "holder": holder,
                           "area": round(p["area"] * frac, 2), "epoch": EPOCH_OLD}
        del live[parent]

    # ---- 4. the 2027 resurvey renumbers every dag in the village ----
    # This is the boundary at which manual reconstruction stops dead, because
    # nowhere outside the settlement record links the old number to the new.
    renumber_map = {"112/1": "341", "112/2": "342"}
    next_new = 400
    for dag in sorted(live):
        if dag not in renumber_map:
            renumber_map[dag] = str(next_new)
            next_new += 1

    eff, rec = "2027-03-31", "2027-07-15"
    survivors: dict[str, dict] = {}
    for old_dag, cur in list(live.items()):
        new_dag = renumber_map[old_dag]
        ro = order("JORIP")
        # A small number of renumberings were matched by name alone, because
        # the settlement sheet for that block is missing. Those are inferred,
        # and anything resting on them can only ever be graded C.
        inferred = 1 if rng.random() < 0.10 else 0
        store.close_valid(cur["id"], eff)
        sid = store.add_state(ParcelState(
            village_code=VILLAGE, dag_no=new_dag, epoch=EPOCH_NEW,
            ulpin=f"AS-{VILLAGE[-3:]}-{new_dag.zfill(6)}",
            patta_no=f"P-{700 + int(next_new) % 97}", pattadar=cur["holder"],
            area_bigha=cur["area"], classification=rng.choice(CLASSES),
            valid_from=eff, valid_to=OPEN_END,
            record_from=rec, record_to=OPEN_END,
            order_no=None if inferred else ro,
            order_date=None if inferred else eff,
            authority=None if inferred else "Director of Land Records and Surveys",
            source_ref="Project Jorip settlement sheet 2027",
            inferred=inferred,
        ))
        store.add_edge(LineageEdge(
            village_code=VILLAGE, edge_type="RENUMBER", event_date=eff,
            from_dag=old_dag, from_epoch=EPOCH_OLD,
            to_dag=new_dag, to_epoch=EPOCH_NEW,
            order_no=None if inferred else ro,
            order_date=None if inferred else eff,
            authority=None if inferred else "Director of Land Records and Surveys",
            source_ref="Project Jorip settlement sheet 2027",
            inferred=inferred,
        ))
        survivors[new_dag] = {"id": sid, "holder": cur["holder"],
                              "area": cur["area"], "epoch": EPOCH_NEW}

    # ---- 5. erosion takes dag 342 in 2031 ----
    if "342" in survivors:
        eff = "2031-08-09"
        eo = order("EROS")
        store.close_valid(survivors["342"]["id"], eff)
        store.add_edge(LineageEdge(
            village_code=VILLAGE, edge_type="EXTINGUISH", event_date=eff,
            from_dag="342", from_epoch=EPOCH_NEW, to_dag=None, to_epoch=None,
            order_no=eo, order_date=eff, authority="Circle Officer",
            source_ref="Char area survey 2031, erosion schedule",
        ))


    # ---- 5b. corrections recorded years after the period they correct ----
    # Record-time closes only here. The original row stays readable for ever,
    # so "what the register said in 2012" and "what we now believe about
    # 2012" can differ, and both can be answered.
    rows = list(store.conn.execute(
        """SELECT * FROM parcel_state
           WHERE record_to = ? AND valid_from BETWEEN '2003-01-01' AND '2018-12-31'
           ORDER BY id""", (OPEN_END,)))
    for r in rng.sample(rows, k=min(4, len(rows))):
        corrected_on = f"{int(r['valid_from'][:4]) + rng.randint(4, 8)}-0{rng.randint(1,9)}-12"
        co = order("CORR")
        store.close_state(r["id"], corrected_on)
        store.add_state(ParcelState(
            village_code=r["village_code"], dag_no=r["dag_no"], epoch=r["epoch"],
            ulpin=r["ulpin"], patta_no=r["patta_no"],
            pattadar=_name(rng),
            area_bigha=round((r["area_bigha"] or 1.0) * rng.uniform(0.92, 1.08), 2),
            classification=r["classification"],
            valid_from=r["valid_from"], valid_to=r["valid_to"],
            record_from=corrected_on, record_to=OPEN_END,
            order_no=co, order_date=corrected_on,
            authority="Circle Officer, correction under s.53 ALRR",
            source_ref=f"Correction order register {corrected_on[:4]}",
        ))

    # ---- 6. a handful of fields recovered from a scanned register ----
    # Below the accuracy floor these are withheld rather than guessed.
    rows = list(store.conn.execute(
        "SELECT id FROM parcel_state WHERE record_from < '2005-01-01' ORDER BY id"))
    for r in rng.sample(rows, k=min(5, len(rows))):
        store.conn.execute(
            "UPDATE parcel_state SET extract_confidence = ?, source_ref = ? WHERE id = ?",
            (round(rng.uniform(0.55, 0.78), 2),
             "Scanned Chitha, Assamese script, handwritten", r[0]))
    store.conn.commit()
    return store


if __name__ == "__main__":
    import os
    out = os.path.join(os.path.dirname(__file__), "..", "data", "village.db")
    out = os.path.abspath(out)
    if os.path.exists(out):
        os.remove(out)
    s = build(out)
    n_state = s.conn.execute("SELECT COUNT(*) FROM parcel_state").fetchone()[0]
    n_edge = s.conn.execute("SELECT COUNT(*) FROM lineage_edge").fetchone()[0]
    print(f"wrote {out}")
    print(f"  {n_state} parcel states, {n_edge} lineage edges")
