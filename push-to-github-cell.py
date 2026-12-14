# Push Nemotron Parse outputs to a new GitHub repo — run AFTER parsing finishes.
# When this cell runs it prints a GitHub link + one-time code:
# open the link in a new tab, enter the code, click Authorize. That's the only manual step.
import os, zipfile, subprocess

REPO_NAME = "nemotron-parse-offshore-docs"
DESCRIPTION = "NVIDIA Nemotron Parse on 4 offshore engineering documents (149 pages): labelled box images, markdown, JSON and HTML gallery."
OUTPUTS_DIR = "/content/nemotron/outputs"
NOTEBOOK = "/content/nemotron-parse-colab.ipynb"  # adjust if your notebook path differs
WORK = "/content/github-push"

# Install GitHub CLI if needed
if subprocess.run(["which", "gh"], capture_output=True).returncode != 0:
    subprocess.run("curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg "
                   "| dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg && "
                   "echo 'deb [arch=amd64 signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] "
                   "https://cli.github.com/packages stable main' > /etc/apt/sources.list.d/github-cli.list && "
                   "apt-get update -qq && apt-get install -y -qq gh", shell=True, check=True)

# Device-flow login: prints a URL + code; open it in a new tab and click Authorize.
# (Skips automatically if already logged in.)
if subprocess.run(["gh", "auth", "status"], capture_output=True).returncode != 0:
    print(">>> Open the link below in a new tab, enter the code, click Authorize <<<")
    subprocess.run(["gh", "auth", "login", "--hostname", "github.com",
                    "--git-protocol", "https", "--web",
                    "--scopes", "repo"], check=True)
subprocess.run(["gh", "auth", "setup-git"], check=True)
me = subprocess.check_output(["gh", "api", "user", "--jq", ".login"], text=True).strip()
print("GitHub user:", me)

# Zip the outputs (split if over GitHub's 100 MB per-file limit)
os.makedirs(WORK, exist_ok=True)
zip_path = os.path.join(WORK, "nemotron-parse-outputs.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(OUTPUTS_DIR):
        for f in files:
            p = os.path.join(root, f)
            z.write(p, os.path.relpath(p, OUTPUTS_DIR))
size_mb = os.path.getsize(zip_path) / 1e6
print(f"Outputs zip: {size_mb:.1f} MB")
if size_mb > 95:
    print("Zip over 95 MB — splitting into parts under the GitHub limit.")
    subprocess.run(["split", "-b", "90M", zip_path, zip_path + ".part-"], check=True)
    os.remove(zip_path)

# --- Structured examples: before (original page) vs after (labelled boxes) ---
import glob, json as _json, collections
EXAMPLE_PAGES = ["nsta_2026_p006", "nsta_2026_p022", "hse_2024_p016", "cormorant_alpha_p036"]
DOC_NAMES = {"nsta_2026": "NSTA — UKCS Decommissioning Cost & Performance Update 2026",
             "hse_2024": "HSE — Offshore Health & Safety Report 2024",
             "cormorant_alpha": "Cormorant Alpha Decommissioning Programme",
             "dnv_rp_b401_1993": "DNV RP-B401 (1993) — Cathodic Protection Design"}
ex_dir = os.path.join(WORK, "examples"); os.makedirs(ex_dir, exist_ok=True)
examples_md, findings = [], []
all_json = sorted(glob.glob(os.path.join(OUTPUTS_DIR, "*.json")))
total_blocks, class_counts = 0, collections.Counter()
for jf in all_json:
    try:
        blocks = _json.load(open(jf))
        if isinstance(blocks, dict): blocks = blocks.get("blocks", [])
        total_blocks += len(blocks)
        for b in blocks: class_counts[b.get("type") or b.get("class") or "unknown"] += 1
    except Exception: pass
for page in EXAMPLE_PAGES:
    after = os.path.join(OUTPUTS_DIR, page + "_boxes.png")
    if not os.path.exists(after): continue
    subprocess.run(["cp", after, os.path.join(ex_dir, page + "_after.png")], check=True)
    # before: re-render original page from the PDF if still on disk
    doc = page.rsplit("_p", 1)[0]; pno = int(page.rsplit("_p", 1)[1])
    pdfs = glob.glob(f"/content/nemotron/**/*{doc}*.pdf", recursive=True) + glob.glob("/content/**/*.pdf", recursive=True)
    before_rel = None
    for pdf in pdfs:
        try:
            import fitz
            d = fitz.open(pdf)
            if pno <= len(d):
                pix = d[pno - 1].get_pixmap(dpi=150)
                pix.save(os.path.join(ex_dir, page + "_before.png"))
                before_rel = f"examples/{page}_before.png"; break
        except Exception: continue
    md_file = os.path.join(OUTPUTS_DIR, page + ".md")
    excerpt = ""
    if os.path.exists(md_file):
        excerpt = "\n".join(open(md_file).read().strip().splitlines()[:12])
    title = DOC_NAMES.get(doc, doc) + f" — page {pno}"
    row = f"### {title}\n\n"
    if before_rel:
        row += f"| Before (original page) | After (Nemotron Parse, labelled boxes) |\n|---|---|\n| ![before]({before_rel}) | ![after](examples/{page}_after.png) |\n\n"
    else:
        row += f"![after](examples/{page}_after.png)\n\n"
    if excerpt:
        row += f"Parsed markdown (excerpt):\n\n```markdown\n{excerpt}\n```\n\n"
    examples_md.append(row)
top_classes = ", ".join(f"{c} ({n})" for c, n in class_counts.most_common(8))
with open(os.path.join(WORK, "README.md"), "w") as f:
    f.write(f"""# {REPO_NAME}

{DESCRIPTION}

## What this is

[NVIDIA Nemotron Parse](https://huggingface.co/nvidia/NVIDIA-Nemotron-Parse-2.0) run over four offshore
engineering PDFs, page by page, extracting layout structure (titles, section headers, tables, charts,
captions, body text) with bounding boxes, plus clean markdown per page.

## Documents

| Document | Pages |
|---|---|
| NSTA — UKCS Decommissioning Cost & Performance Update 2026 | 40 |
| HSE — Offshore Health & Safety Report 2024 | 24 |
| Cormorant Alpha Decommissioning Programme | 39 |
| DNV RP-B401 (1993) — Cathodic Protection Design | 46 |
| **Total** | **149** |

## Findings

- **{len(all_json)} pages parsed**, **{total_blocks} layout blocks** detected in total.
- Most common block types: {top_classes}.
- Run in Google Colab on an NVIDIA L4 (bfloat16), ~5 s/page. A T4 ran out of memory at 200 DPI; the L4 handled every page.

## Examples — before / after

{chr(10).join(examples_md)}
## Outputs

Unzip `nemotron-parse-outputs.zip` (join `.part-*` files first if split) and open `index.html` for the full gallery.

```
examples/                     before/after images used in this README
nemotron-parse-colab.ipynb    the Colab notebook that produced everything
nemotron-parse-outputs.zip    all outputs:
  index.html                  gallery, one card per page
  <doc>_p<NNN>_boxes.png      page image with labelled bounding boxes
  <doc>_p<NNN>.md             parsed markdown
  <doc>_p<NNN>.json           layout blocks (class + coordinates)
  <doc>_p<NNN>_raw.txt        raw model output
```

## Reproduce

Open `nemotron-parse-colab.ipynb` in Google Colab, select an L4 (or better) GPU runtime, Run all.
The model is public — no Hugging Face token needed.
""")
if os.path.exists(NOTEBOOK):
    subprocess.run(["cp", NOTEBOOK, WORK], check=True)

def run(*cmd):
    subprocess.run(cmd, cwd=WORK, check=True)

run("git", "init", "-b", "main")
run("git", "config", "user.email", f"{me}@users.noreply.github.com")
run("git", "config", "user.name", me)
run("git", "add", "-A")
run("git", "commit", "-m", "Nemotron Parse offshore docs: notebook + zipped outputs (149 pages)")

# Create the repo and push (if it already exists, just push to it)
r = subprocess.run(["gh", "repo", "create", REPO_NAME, "--public",
                    "--description", DESCRIPTION,
                    "--source", WORK, "--remote", "origin", "--push"],
                   capture_output=True, text=True)
if r.returncode != 0:
    print(r.stdout, r.stderr)
    run("git", "remote", "add", "origin", f"https://github.com/{me}/{REPO_NAME}.git")
    run("git", "push", "-u", "origin", "main", "--force")
print("Pushed: https://github.com/%s/%s" % (me, REPO_NAME))
