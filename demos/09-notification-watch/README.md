# 09. Notification watch

The standing job around demo 05. Hashes tracked sources, reports a change
once, and leads with the substantive ones.

```bash
python src/watch.py --run 1 --date 2026-12-01 --reset   # baseline
python src/watch.py --run 2 --date 2026-12-08           # a real change, a tidy-up, a dead link
python src/watch.py --run 3 --date 2026-12-15           # the dead source returns, amended
```

## Why a watcher and not just a differ

Demo 05 diffs two versions you already have. The harder problem is noticing
that a second version exists. Departments replace a PDF at the same URL, amend
a schedule without reissuing it, and withdraw a circular quietly. Nobody is
notified. A team finds out when a deadline has already passed.

## Three behaviours that matter

**An unreachable source is STALE, never unchanged**, and the digest reports
how long since the last good copy. Silence from a monitor reads as "nothing
happened", which is the single most dangerous thing a watcher can imply.

**Changes are classified by demo 05's differ**, imported rather than
reimplemented. Two copies of the substantive-change rules would drift, and the
copy inside the watcher would be the stale one. The digest sorts by
substantive count, so a changed time limit leads and a capitalisation fix does
not.

**A first sighting is NEW, not a change.** There is nothing to diff against,
and pretending otherwise invents a baseline.

A source that goes dark and comes back is diffed against its last good copy,
not against nothing.

## Running it for real

`fetch()` is the only seam. Offline it reads a snapshot directory so the demo
is deterministic and the tests do not depend on a government website being up.
Point it at `requests.get` and everything downstream is unchanged.

Content is hashed after whitespace normalisation, so a reflowed page is not a
change.
