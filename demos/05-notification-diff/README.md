# 05. Notification diff

Compares two versions of a government notification and separates substantive
change from drafting.

```bash
python src/diffnote.py
python src/diffnote.py --old path/v1.txt --new path/v2.txt
```

Departments reissue notifications constantly, and the usual way to find what
moved is to read both versions side by side. This splits them by clause number
and flags the amendments that change a time limit, a fee, an obligation, a
discretion, a liability, an authority, a restriction or a reporting duty,
because those are the ones a reader needs first.

A catch-all also flags any clause that simply gains a material amount of new
text, so a new requirement is not filed as drafting merely because no keyword
happened to change. That rule exists because the first version of this
classifier missed a clause that added "and shall be excluded from bulk access".

Output marks word-level insertions and deletions inline, with unchanged runs
elided.
