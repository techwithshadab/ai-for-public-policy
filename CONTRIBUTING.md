# Contributing

The bar for a new demo here is narrow and worth stating.

**It has to run.** `make all` must pass, and CI runs it on every push. A demo
that needs an API key to do anything is not a demo; make the offline path the
default and the model optional.

**It has to be able to refuse.** Every tool in this repository can say "I do
not know" or "I will not certify this", with a rule behind the refusal that a
reader could apply themselves. A tool that answers everything does not belong
here, whatever it answers well.

**No real personal data, ever.** Land records, consultation submissions and
case files are sensitive. Generate synthetic data, and say so prominently.

**Numbers come from code or from a named source.** No figure should appear in
a README or an output that cannot be traced to a script in the repository or
to a citation. See `docs/workflows.md`, stage 2.

## Adding a demo

```
demos/NN-your-demo/
├── README.md        what it does, and what it refuses to do
├── src/             the code
├── data/            synthetic inputs, or a generator
└── tests/           at least one test of the refusal path
```

Add a row to the table in the root README and a line to the `all` target in
the Makefile.
