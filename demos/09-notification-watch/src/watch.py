"""Watch a set of government pages and report only what changed.

Demo 05 diffs two versions of a notification you already have. The harder
part in practice is noticing that a second version exists. Departments
replace a PDF at the same URL, amend a schedule without reissuing it, and
quietly withdraw a circular. Nobody is notified. A team finds out when a
deadline has already passed.

This is the standing job around the differ: a content hash per tracked
source, a stored state file, and a digest that reports a change once. It
runs offline against snapshot files so the demo is deterministic and so the
test suite does not depend on a government website being up. The fetch
function is a single seam; point it at requests.get and the rest is
unchanged.

Three behaviours worth noticing, because they are where watchers usually go
wrong. A source that fails to fetch is reported as STALE with the age of the
last good copy, never as unchanged, because silence from a monitor reads as
"nothing happened". A change is classified by running demo 05's differ over
it, so the digest leads with the amendments that move a duty or a deadline
rather than listing every source that wobbled. And a first sighting is
recorded as NEW rather than as a change, because there is nothing to diff
against and pretending otherwise invents a baseline.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SNAPSHOTS = os.path.join(DATA, "snapshots")
STATE = os.path.join(DATA, "state.json")

sys.path.insert(
    0, os.path.join(HERE, "..", "..", "05-notification-diff", "src")
)

STALE_AFTER_DAYS = 7


def load_differ():
    """Demo 05 does the classification. Imported rather than reimplemented:
    two copies of the substantive-change rules would drift apart, and the
    one in the watcher would be the stale one."""
    try:
        import diffnote
        return diffnote
    except Exception:
        return None


def fetch(source, run):
    """The seam. Offline it reads a snapshot for this run; online it would be
    an HTTP GET. Returns (text, error)."""
    path = os.path.join(SNAPSHOTS, f"run{run}", source["file"])
    if not os.path.exists(path):
        return None, "not retrievable (snapshot absent for this run)"
    with open(path, encoding="utf-8") as fh:
        return fh.read(), None


def digest_of(text):
    normalised = " ".join(text.split())
    return hashlib.sha256(normalised.encode("utf-8")).hexdigest()[:16]


def load_state():
    if not os.path.exists(STATE):
        return {}
    with open(STATE, encoding="utf-8") as fh:
        return json.load(fh)


def save_state(state):
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, sort_keys=True)


def classify(old_text, new_text, differ):
    """Ask demo 05 whether the change touches an obligation, a time limit, a
    fee or a liability. compare() returns (changed, inserted, removed): an
    inserted or removed clause counts as substantive on its own, since a
    clause appearing or vanishing always changes what the notification
    requires."""
    if differ is None or old_text is None:
        return None, []
    try:
        changed, inserted, removed = differ.compare(old_text, new_text)
    except Exception:
        return None, []

    count, labels = 0, []
    for ch in changed:
        if ch.kinds:
            count += 1
            labels.extend(ch.kinds)
    if inserted:
        count += len(inserted)
        labels.append(f"{len(inserted)} clause(s) inserted")
    if removed:
        count += len(removed)
        labels.append(f"{len(removed)} clause(s) removed")
    return count, sorted(set(labels))


def check(sources, run, now, differ):
    state = load_state()
    results = []

    for source in sources:
        sid = source["id"]
        prior = state.get(sid, {})
        text, error = fetch(source, run)

        if error:
            last_seen = prior.get("last_seen")
            age = None
            if last_seen:
                age = (now - dt.date.fromisoformat(last_seen)).days
            results.append(
                {
                    "id": sid, "title": source["title"], "status": "STALE",
                    "detail": error, "age_days": age,
                }
            )
            continue

        new_digest = digest_of(text)

        if not prior:
            state[sid] = {
                "digest": new_digest,
                "last_seen": now.isoformat(),
                "last_change": now.isoformat(),
                "text": text,
            }
            results.append(
                {"id": sid, "title": source["title"], "status": "NEW",
                 "detail": "first sighting, recorded as the baseline"}
            )
            continue

        if new_digest == prior["digest"]:
            state[sid]["last_seen"] = now.isoformat()
            results.append(
                {"id": sid, "title": source["title"], "status": "UNCHANGED",
                 "detail": f"unchanged since {prior.get('last_change')}"}
            )
            continue

        substantive, labels = classify(prior.get("text"), text, differ)
        state[sid] = {
            "digest": new_digest,
            "last_seen": now.isoformat(),
            "last_change": now.isoformat(),
            "text": text,
        }
        results.append(
            {
                "id": sid, "title": source["title"],
                "status": "CHANGED",
                "substantive": substantive,
                "labels": labels,
                "detail": f"last changed {prior.get('last_change')}",
                "url": source.get("url", ""),
            }
        )

    save_state(state)
    return results


def report(results, now):
    changed = [r for r in results if r["status"] == "CHANGED"]
    stale = [r for r in results if r["status"] == "STALE"]
    new = [r for r in results if r["status"] == "NEW"]
    same = [r for r in results if r["status"] == "UNCHANGED"]

    # Substantive first: a digest sorted by source id buries the one entry
    # that matters among the ones that do not.
    changed.sort(key=lambda r: -(r["substantive"] or 0))

    print(f"NOTIFICATION WATCH  {now.isoformat()}")
    print("=" * 74)
    print(f"{len(results)} sources tracked  |  {len(changed)} changed  |  "
          f"{len(stale)} not retrievable  |  {len(new)} new  |  "
          f"{len(same)} unchanged")
    print()

    if changed:
        print("CHANGED")
        for r in changed:
            n = r["substantive"]
            if n is None:
                head = "changed, not classified"
            elif n == 0:
                head = "changed, drafting only"
            else:
                head = f"{n} substantive change(s): {', '.join(r['labels'])}"
            print(f"  [{r['id']}] {r['title']}")
            print(f"      {head}")
            print(f"      {r['detail']}")
            if r.get("url"):
                print(f"      {r['url']}")
            print()

    if stale:
        print("NOT RETRIEVABLE")
        for r in stale:
            age = r["age_days"]
            warn = ""
            if age is not None and age >= STALE_AFTER_DAYS:
                warn = f"  <-- no good copy for {age} days"
            elif age is not None:
                warn = f"  (last good copy {age} days ago)"
            print(f"  [{r['id']}] {r['title']}{warn}")
            print(f"      {r['detail']}")
        print("  A source that cannot be fetched is not a source that did not")
        print("  change. Check these by hand before relying on the digest.")
        print()

    if new:
        print("NEW TO THE WATCH LIST")
        for r in new:
            print(f"  [{r['id']}] {r['title']}")
            print(f"      {r['detail']}")
        print()

    if not changed and not stale and not new:
        print("Nothing moved. No action.")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run", type=int, default=1,
                    help="which snapshot set to read (1, 2 or 3)")
    ap.add_argument("--date", default=None, help="ISO date to stamp the run")
    ap.add_argument("--reset", action="store_true",
                    help="forget stored state and start from scratch")
    args = ap.parse_args()

    if args.reset and os.path.exists(STATE):
        os.remove(STATE)

    with open(os.path.join(DATA, "sources.json"), encoding="utf-8") as fh:
        sources = json.load(fh)

    now = dt.date.fromisoformat(args.date) if args.date else dt.date.today()
    differ = load_differ()
    report(check(sources, args.run, now, differ), now)


if __name__ == "__main__":
    main()
