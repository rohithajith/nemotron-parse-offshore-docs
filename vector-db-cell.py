# Build a vector DB from the parsed markdown — run after parsing stops, before the GitHub push cell.
# Embeds every parsed page's markdown (chunked) with a small open model and saves a
# Chroma database folder + a chunks.jsonl, so nothing parsed goes to waste and the
# content is searchable. The push cell zips outputs; this folder is copied into outputs first.
import os, glob, json, shutil, subprocess

OUTPUTS_DIR = "/content/nemotron/outputs"
VDB_DIR = "/content/nemotron/vector-db"

subprocess.run(["pip", "install", "-q", "chromadb", "sentence-transformers"], check=True)
from sentence_transformers import SentenceTransformer
import chromadb

model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path=VDB_DIR)
col = client.get_or_create_collection("offshore_docs", metadata={"hnsw:space": "cosine"})

def chunk(text, size=1200, overlap=200):
    text = text.strip()
    if len(text) <= size:
        return [text] if text else []
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i + size])
        i += size - overlap
    return out

ids, docs, metas = [], [], []
for md in sorted(glob.glob(os.path.join(OUTPUTS_DIR, "*.md"))):
    page = os.path.basename(md)[:-3]
    doc = page.rsplit("_p", 1)[0]
    pno = int(page.rsplit("_p", 1)[1])
    for j, c in enumerate(chunk(open(md).read())):
        ids.append(f"{page}#{j}"); docs.append(c)
        metas.append({"doc": doc, "page": pno, "chunk": j, "source_file": os.path.basename(md)})

print(f"{len(docs)} chunks from {len(glob.glob(os.path.join(OUTPUTS_DIR, '*.md')))} pages")
emb = model.encode(docs, show_progress_bar=True, normalize_embeddings=True).tolist()
for i in range(0, len(ids), 500):
    col.upsert(ids=ids[i:i+500], documents=docs[i:i+500],
               embeddings=emb[i:i+500], metadatas=metas[i:i+500])
print("Vector DB count:", col.count())

# Portable copy of the chunks + a quick sanity search
with open(os.path.join(VDB_DIR, "chunks.jsonl"), "w") as f:
    for i, d, m in zip(ids, docs, metas):
        f.write(json.dumps({"id": i, "text": d, **m}) + "\n")
q = "decommissioning cost estimate"
res = col.query(query_embeddings=model.encode([q], normalize_embeddings=True).tolist(), n_results=3)
print("Sanity search:", q)
for doc_id, meta in zip(res["ids"][0], res["metadatas"][0]):
    print(" -", doc_id, meta)

# Copy into outputs so the GitHub push zip includes it
dest = os.path.join(OUTPUTS_DIR, "vector-db")
if os.path.exists(dest): shutil.rmtree(dest)
shutil.copytree(VDB_DIR, dest)
print("Copied to", dest)
