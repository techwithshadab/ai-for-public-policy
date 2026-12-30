"""Land Record Time Machine, demo UI.

Run:  streamlit run app.py

Six minutes of screen-share, in four moves:
  1. pick a parcel the 2027 resurvey renumbered
  2. drag the date back past the resurvey and watch it resolve to its old dag
  3. show the two readings diverging where a correction was recorded late
  4. show the reliability grade, and a grade C refusing to certify
"""
from __future__ import annotations

import os
import sys
from datetime import date

import pandas as pd
import streamlit as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from generate_village import build          # noqa: E402
from model import OPEN_END, Store           # noqa: E402
from timemachine import TimeMachine         # noqa: E402

DB = os.path.join(os.path.dirname(__file__), "data", "village.db")

GRADE_COLOUR = {"A": "#1a7f4b", "B": "#9a6700", "C": "#9a2222"}
GRADE_MEANS = {
    "A": "Every transition is backed by a numbered, dated order. Relyable; certifiable.",
    "B": "The chain is complete, but something rests on a register entry with no "
         "retrievable order. Certifiable with the gap disclosed.",
    "C": "Something was inferred, or an extracted field fell below the accuracy "
         "floor. Indicative only. Not issuable as a certificate.",
}


@st.cache_resource
def get_store() -> Store:
    if not os.path.exists(DB):
        os.makedirs(os.path.dirname(DB), exist_ok=True)
        build(DB)
    return Store(DB)


def rows_to_df(rows) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()
    keep = ["dag_no", "patta_no", "pattadar", "area_bigha", "classification",
            "valid_from", "valid_to", "record_from", "record_to",
            "order_no", "order_date", "source_ref", "extract_confidence"]
    df = pd.DataFrame([{k: r[k] for k in keep} for r in rows])
    return df.replace({OPEN_END: "open"})


st.set_page_config(page_title="Land Record Time Machine", layout="wide")
store = get_store()
tm = TimeMachine(store)

st.title("Land Record Time Machine")
st.caption(
    "Rebuilds how a land parcel's record stood on a past date, walking back "
    "through partitions, resurvey renumbering and erosion. Synthetic village "
    "data. Built for Problem Statement 2, India Conference at Harvard Policy "
    "Hackathon 2027."
)

with st.sidebar:
    st.header("Query")
    village = st.selectbox("Village", store.villages())
    parcels = [f"{d}  (epoch {e})" for _, d, e in store.all_parcels(village)]
    default = next((i for i, p in enumerate(parcels) if p.startswith("342 ")), 0)
    choice = st.selectbox("Parcel (dag)", parcels, index=default)
    dag = choice.split("  ")[0]
    epoch = choice.split("epoch ")[1].rstrip(")")
    year = st.slider("Position as on (year)", 1996, 2032, 2007)
    month = st.slider("Month", 1, 12, 1)
    as_on = f"{year}-{month:02d}-01"
    st.markdown("---")
    st.markdown(
        "**Try this.** Pick dag 342, set the year to 2029, then drag back to "
        "2020 and again to 2007. The parcel resolves to 112/2 and then to 112, "
        "because the resurvey renumbered it and a partition created it."
    )

r = tm.rebuild(village, dag, epoch, as_on)

c1, c2, c3 = st.columns([2, 2, 3])
c1.metric("Queried", f"dag {dag}", f"epoch {epoch}")
c2.metric("Resolves to", f"dag {r.resolved_dag}", f"epoch {r.resolved_epoch}")
c3.markdown(
    f"<div style='padding:12px;border-radius:8px;background:{GRADE_COLOUR[r.grade]};"
    f"color:white'><b>Reliability grade {r.grade}</b><br/>"
    f"<span style='font-size:0.85em'>{GRADE_MEANS[r.grade]}</span></div>",
    unsafe_allow_html=True,
)

st.markdown("### Why that grade")
for reason in r.grade_reasons:
    st.write(f"- {reason}")

left, right = st.columns(2)
with left:
    st.markdown("#### As the register recorded it")
    st.caption("What was on the page on that date. The reading a court examining "
               "an old deed needs.")
    df = rows_to_df(r.as_registered)
    st.dataframe(df, use_container_width=True) if not df.empty else st.info(
        "No entry stood in the register on this date.")
with right:
    st.markdown("#### As we now believe it was")
    st.caption("Current best understanding of that date, including corrections "
               "recorded later. The reading a lender assessing a chain needs.")
    df2 = rows_to_df(r.as_believed)
    st.dataframe(df2, use_container_width=True) if not df2.empty else st.info(
        "Nothing is currently believed to have been true of this parcel then.")

if not df.empty and not df2.empty:
    a = df.iloc[0].to_dict()
    b = df2.iloc[0].to_dict()
    diffs = [k for k in ("pattadar", "area_bigha", "classification")
             if a.get(k) != b.get(k)]
    if diffs:
        st.warning(
            "The two readings differ on " + ", ".join(diffs) +
            ". A correction was recorded after the fact, so what the register "
            "said at the time is not what is now believed about that time. "
            "Both answers are correct, to different questions."
        )

st.markdown("### Chain of events since that date")
if r.chain:
    st.table(pd.DataFrame([{
        "date": s.event_date,
        "event": s.edge_type,
        "from": f"{s.from_dag} ({s.from_epoch})" if s.from_dag else "",
        "to": f"{s.to_dag} ({s.to_epoch})" if s.to_dag else "extinguished",
        "order": s.order_no or ("inferred" if s.inferred else "no order traced"),
        "authority": s.authority or "",
        "source": s.source_ref or "",
    } for s in reversed(r.chain)]))
else:
    st.write("No intervening transitions.")

if r.withheld_fields:
    st.markdown("### Withheld")
    st.caption("Below the published accuracy floor, a field is withheld rather "
               "than guessed.")
    for w in r.withheld_fields:
        st.write(f"- {w}")

st.markdown("### Reliance certificate")
if r.certifiable:
    st.code(tm.certificate(r), language="text")
else:
    st.error("Grade C. This view is indicative only and is not issuable as a "
             "certificate. Showing it anyway, marked as uncertified, is the "
             "whole point: the system says what it does not know.")
    with st.expander("Show the uncertified view"):
        st.code(tm.certificate(r), language="text")
