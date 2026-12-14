# Nemotron Parse — Offshore Documents (Google Colab)

Parsing experiment using **NVIDIA Nemotron Parse 2.0** on offshore engineering
documents, run in Google Colab on an L4 GPU (BF16).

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
  (TITLE, SECTION-HEADER, TABLE, CHART, …)
- `<doc>_pNNN.md` — parsed markdown
- `<doc>_pNNN.json` — structured blocks
- `<doc>_pNNN_raw.txt` — raw model output

Plus an `index.html` gallery (one card per page: annotated image, block
count, markdown, file links) and a **Chroma vector DB** built from the parsed
pages (111 chunks, `chunks.jsonl` + persisted store). A sanity search for
"decommissioning cost estimate" correctly retrieved NSTA pages.

The full outputs (299 files, 29.1 MB) were packaged as
`nemotron-parse-offshore-docs.zip`. The zip is not in this repo (binary,
over the push limit) — regenerate it by running the notebook, or see the
gallery/outputs structure described above.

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

## Notes

- Pinned installs match the original experiment (transformers 5.6.1 etc.).
  `postprocessing.py` and `latex2html.py` are fetched from the HF repo
  `nvidia/NVIDIA-Nemotron-Parse-2.0` (latex2html is not on PyPI).
- An expired Hugging Face token in Colab Secrets can break model download;
  the model is public, so no token is required.
