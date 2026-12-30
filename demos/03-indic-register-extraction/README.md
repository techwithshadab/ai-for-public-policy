# 03. Indic register extraction

Reads scanned Assamese and Bengali land registers with a published accuracy
floor and a provenance pointer on every field.

```bash
python src/extract.py --pages 6
python src/extract.py --json
```

No production-grade recogniser exists for handwritten Indic registers, so a
pipeline that always returns an answer is lying. This one withholds any field
it read below the floor of 0.80 and queues it for a clerk, and marks a page
unusable when an identifying field is missing rather than returning a partial
record that looks complete.

Every accepted field carries the register, page and order number a reviewer
can go back to.

`recognise()` is a deterministic stub so the demo runs offline. The production
path is a model from AIKosh or the Bhashini stack under the IndiaAI Mission,
running on state infrastructure, because records this sensitive should not
leave the country to be transcribed. Swapping it is a one-function change.
