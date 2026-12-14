# Nemotron Parse — Offshore Engineering Documents

Parsing experiment using **NVIDIA Nemotron Parse 2.0** on real offshore
engineering documents, run in Google Colab on an L4 GPU (BF16).

The point of the experiment: offshore PDFs are full of charts, cost tables,
contents pages and dense regulatory text. Plain OCR loses all of that
structure. Nemotron Parse reads the page like an engineer would — it finds
every block, labels what it is (TITLE, TABLE, CHART, CAPTION, LIST-ITEM…),
and returns structured markdown + JSON that downstream systems can query.

## Results (14 Dec 2026 run)

Stopped at **72 of 149 pages** by design; everything parsed was captured.

| Document | Pages parsed |
|---|---|
| NSTA UKCS Decommissioning 2026 | 40 / 40 |
| HSE Offshore Statistics 2024 | 24 / 24 |
| Cormorant Alpha decommissioning programme | 8 / 39 |
| DNV-RP-B401 1993 | 0 / 46 |
| **Total** | **72 / 149** |

Per page the run produced:

- `<doc>_pNNN_boxes.png` — page image with labelled bounding boxes
- `<doc>_pNNN.md` — parsed markdown (block types kept as comments)
- `<doc>_pNNN.json` — structured blocks
- `<doc>_pNNN_raw.txt` — raw model output

Plus an `index.html` gallery (one card per page: annotated image, block
count, markdown, file links) and a **Chroma vector DB** built from the parsed
pages (111 chunks, `chunks.jsonl` + persisted store). A sanity search for
"decommissioning cost estimate" correctly retrieved the NSTA pages below.

The full outputs (299 files, 29.1 MB) were packaged as
`nemotron-parse-offshore-docs.zip`. The zip is not in this repo (binary,
over the push limit) — regenerate it by running the notebook.

---

## Examples — what the model actually understands

Each example shows the page with the model's labelled bounding boxes
("after"), and the structured markdown it extracted from that page.

### 1. Chart → data table (NSTA decommissioning spend)

The model doesn't just see a bar chart — it reads the values off it and
returns them as a table, keeping the caption and surrounding text attached.

![NSTA page with labelled boxes](examples/nsta_2026_p006_boxes.png)

Extracted markdown ([full file](examples/nsta_2026_p006.md)):

```markdown
<!-- Title -->
Decommissioning spend and cost estimate

<!-- Text -->
UKCS decommissioning expenditure totalled £2.6 billion in 2025, in line with
industry forecasts and a record high for the basin (Figure 1).

<!-- Caption -->
**Figure 1: Actual decommissioning spend**

<!-- Chart -->
| Year | £ billion |
| --- | --- |
| 2023 | 2.0 |
| 2024 | 2.4 |
| 2025 | 2.6 |
```

### 2. Engineering cost table (Cormorant Alpha decommissioning programme)

A provisional decommissioning cost breakdown — every row recovered in order,
including the "provided in confidence" entries, with the table caption and
the following section kept separate.

![Cormorant Alpha costs page with labelled boxes](examples/cormorant_alpha_p036_boxes.png)

Extracted markdown ([full file](examples/cormorant_alpha_p036.md)):

```markdown
<!-- Section-header -->
## 6.5 Costs

<!-- Table -->
| Item | Estimated Cost (£m) |
| --- | --- |
| Operator Project Management | Provided to OPRED in confidence |
| Facility Running / Owner Costs | Provided to OPRED in confidence |
| Well Plug & Abandonment | Provided to OPRED in confidence |
| Facilities Make Safe | Provided to OPRED in confidence |
| Topside Preparation | Provided to OPRED in confidence |
| Topsides Removal | Provided to OPRED in confidence |
| Jacket / Substructure Removal | Provided to OPRED in confidence |
| TOTAL | Provided to OPRED |

<!-- Caption -->
TABLE 6.1 PROVISIONAL DECOMISSIONING PROGRAMME COSTS
```

### 3. Regulatory statistics page (HSE Offshore Statistics 2024)

Headers, sub-headers and list items are distinguished, so the numbers stay
attached to the right category — inspections vs investigations vs incidents.

![HSE executive summary page with labelled boxes](examples/hse_2024_p005_boxes.png)

Extracted markdown ([full file](examples/hse_2024_p005.md)):

```markdown
<!-- Title -->
## Executive summary

<!-- Section-header -->
### Regulatory activity in 2024:

<!-- List-item -->
There were 125 inspections undertaken at 102 offshore installations

<!-- List-item -->
20 investigations were commenced

<!-- List-item -->
78 safety cases were assessed

<!-- Section-header -->
#### Dutyholder incidents in 2024:

<!-- List-item -->
There were 180 dangerous occurrences reported

<!-- List-item -->
There were 92 hydrocarbon releases
```

### 4. Engineering standard contents page (DNV-RP-B401)

Dense two-column contents of a cathodic-protection recommended practice —
section numbers, titles and page references separated cleanly. This is the
kind of page that breaks naive PDF text extraction.

![DNV-RP-B401 contents page with labelled boxes](examples/dnv_rp_b401_1993_p002_boxes.png)

---

## How to run

1. Upload `nemotron-parse-colab.ipynb` to Google Colab (or open it from Drive).
2. Runtime → Change runtime type → **GPU**. Pick the best your plan allows:
   **A100** first choice, else **L4**, else **T4** (T4 may OOM at 200 DPI —
   lower `DPI` to 150 in the config cell if so).
3. Runtime → **Run all**. No API keys needed (model and PDFs are public).

The notebook auto-selects precision (BF16 on A100/L4, float16 on T4) and is
idempotent — re-running skips pages already parsed, so if the runtime
disconnects, just Run all again. At ~5 s/page on L4, all 149 pages take
roughly 12 minutes.

## Files

- `nemotron-parse-colab.ipynb` — the full experiment notebook
- `vector-db-cell.py` — builds the Chroma vector DB from parsed markdown
- `push-to-github-cell.py` — packages outputs and pushes them to GitHub
  (reads a token from Colab Secrets as `GITHUB_TOKEN`; never hard-code one)
- `examples/` — sample annotated pages + extracted markdown shown above

## Notes

- Pinned installs match the original experiment (transformers 5.6.1 etc.).
  `postprocessing.py` and `latex2html.py` are fetched from the HF repo
  `nvidia/NVIDIA-Nemotron-Parse-2.0` (latex2html is not on PyPI).
- An expired Hugging Face token in Colab Secrets can break model download;
  the model is public, so no token is required.
