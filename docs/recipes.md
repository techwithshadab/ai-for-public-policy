# Recipes

`workflows.md` describes the stages. This describes the runs: five pieces of
work that come up repeatedly in policy teams, each as a sequence you can
follow, with the demo that does each step and the point where a human has to
decide something.

The demos are small on purpose. The value is in the order they go in and in
the checks between them, not in any one of them.

---

## 1. Produce a brief that survives a fact-check

The failure this prevents is specific. A draft accumulates figures over
several rounds. Each one is plausible, consistent with the figures around it
and formatted like a real number. Some were never looked up. They survive
review because reviewers read for argument, not provenance, and because a
fabricated number that fits the argument is by construction the hardest kind
to notice.

1. **Draft with a sources register from the first sentence**, not at the end.
   One JSON file, one entry per source, an id you cite inline. Retrofitting
   citations means reconstructing where you got things, which is where
   invented attributions come from.
2. **Run the auditor after every substantive edit.**
   `python demos/06-claim-provenance/src/audit.py --doc draft.md --sources sources.json`
3. **Fix by deletion first.** For each unsourced figure, the question is not
   "where can I find a source for this" but "does the argument need this
   number". Most do not. An argument that rests on a figure you cannot source
   is weaker with the figure in it, because one challenged number discredits
   the rest.
4. **Treat a broken marker as worse than a missing one.** A citation pointing
   at nothing reads as sourced to anyone skimming.
5. **Wire it into CI** so a pull request with an unsourced figure fails like a
   failing test. The CI job in this repo does exactly that.
6. **Human step:** somebody reads each source and confirms it says what the
   sentence claims. The auditor checks that a source exists, not that it
   supports the claim. No tool in this repo does that, and you should be
   suspicious of one that says it can.

---

## 2. Respond to a public consultation without overstating what it found

The trap is reporting theme counts from a skewed response base, so that the
loudest district becomes "what stakeholders said".

1. **Check the base before reading the content.**
   `python demos/08-consultation-coverage/src/coverage.py --by district`
   Then again by holding class, or whatever stratification matters.
2. **Read the two lists at the bottom first.** Strata with no denominator and
   strata with no responses are the ones a thematic summary will silently
   drop. Act on them while the consultation is still open: a gap you can close
   with outreach beats a caveat in the final report.
3. **Cluster the responses.**
   `python demos/02-consultation-triage/src/triage.py`
4. **Report themes within a stratum, or weight them, and say which you did.**
   If the base is skewed, a raw count across the whole consultation is not a
   measure of how widely a view is held.
5. **Quote every theme to a submission.** A theme you cannot quote is a theme
   you inferred.
6. **Human step:** deciding whether an under-represented stratum means run
   more outreach or record the limitation. That is a judgement about
   legitimacy, not a number.

---

## 3. Answer "what did the record say on this date"

The question behind most land disputes, and the one a current-state register
cannot answer at all.

1. **Build the store.**
   `python demos/01-land-record-time-machine/src/generate_village.py`
2. **Keep valid time and record time apart.** When a right took effect is one
   axis; when the register came to say so is another. Collapsing them loses
   the only evidence that a correction happened, which is usually the fact in
   dispute.
3. **Extract from the scanned registers with a floor.**
   `python demos/03-indic-register-extraction/src/extract.py`
   A field read below the floor is withheld, not guessed, and taints the
   chain's grade.
4. **Walk the chain.** `python demos/01-land-record-time-machine/app.py`
   gives you the side-by-side: what the register recorded, and what we now
   believe was true of that date.
5. **Read the grade before the answer.** A is certifiable. B is certifiable
   with the gap disclosed. C is indicative and never issuable, however
   confident the chain looks.
6. **Human step:** everything at grade C. The tool's job is to route those to
   a person quickly, not to resolve them.

---

## 4. Decide an application and be able to defend the decision

1. **Put the rules in data.** A criterion is a row with a field, an operator,
   a value and the clause it comes from. A notification changing a threshold
   should be an edit a revenue officer can check, not a code change.
2. **Run it.** `python demos/07-eligibility-reasoner/src/eligible.py`
3. **Keep three outcomes.** Eligible, not eligible, and cannot determine. Most
   counter-level unfairness comes from the third being collapsed into the
   second: the applicant was not refused on the merits, a field was blank, and
   nobody told them which one.
4. **Report every failing criterion, not the first.** An applicant told one
   reason will fix it, return, and be refused for the next.
5. **Attach the clause to the refusal**, because a refusal without one cannot
   be appealed.
6. **Human step:** the decision itself, wherever the result is anything other
   than a clean pass on complete data. The engine lays out the reasoning; it
   does not hold the delegation.

---

## 5. Keep up with a rule that keeps changing

1. **List the sources** you actually depend on in `sources.json`. Keep it
   short. A watch list nobody reads is worse than none, because it manufactures
   a feeling of coverage.
2. **Run the watcher on a schedule.**
   `python demos/09-notification-watch/src/watch.py`
3. **Read the unreachable list every time.** A source that failed to fetch is
   not a source that did not change, and a monitor that stays quiet about it
   is actively misleading.
4. **Let the differ sort the queue.**
   `python demos/05-notification-diff/src/diffnote.py` separates a changed
   obligation, time limit, fee or liability from a drafting tidy-up, so the
   digest leads with the one entry that matters.
5. **Human step:** deciding what a substantive change means for work in
   flight. The watcher tells you the deadline moved from 5 days to 15. What
   that does to your commitments is yours.

---

## What runs these

Demos 03, 05, 06, 07 and 09 are standard library only. Demos 01, 02, 04 and 08
add pandas, scikit-learn and Streamlit. Nothing here calls a hosted model, so
every output in this repo is reproducible from a clean checkout and nothing
leaves the machine.

That is deliberate but not a recommendation to avoid models. A model is the
right tool for the stages this repo does not automate: reading a source and
confirming it says what you claim, drafting prose, summarising a cluster once
the cluster is grounded. Use it there, under the gates above, and keep the
arithmetic and the provenance in code that you can test.
