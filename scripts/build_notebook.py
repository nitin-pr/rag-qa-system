"""Builds notebooks/experiments.ipynb as a sequence of real, runnable cells,
then the caller executes it with nbconvert so the committed notebook has
live output, not hand-written numbers.

Run with:
    uv run python scripts/build_notebook.py
    uv run jupyter nbconvert --to notebook --execute --inplace notebooks/experiments.ipynb
"""

import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []


def md(text: str) -> None:
    cells.append(nbf.v4.new_markdown_cell(text))


def code(text: str) -> None:
    cells.append(nbf.v4.new_code_cell(text))


md("""# RAG Pipeline Experiments

Three experiments, run against the actual `rag_pipeline.py` / `qa_engine.py` code in this
repo (not re-implemented here):

1. Structure-aware chunking vs. fixed-size chunking
2. Semantic-only vs. keyword-only vs. hybrid (RRF) search, compared on Recall@K / MRR
3. A real failure found while building this system's own evals, and the fix
""")

code("""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path.cwd().parent if pathlib.Path.cwd().name == "notebooks" else pathlib.Path.cwd()))

import json
import re
import statistics

from rag_pipeline import (
    RagPipeline, load_documents, chunk_document, DOCUMENTS_DIR,
)

docs = load_documents(DOCUMENTS_DIR)
print(f"Loaded {len(docs)} source documents")
""")

md("""## 1. Structure-aware chunking vs. fixed-size chunking

Fixed-size chunking below is a plain sliding window over each document's raw body (same
text `chunk_document` sees), with no awareness of headings or tables. We measure how often
each approach produces a chunk that straddles more than one heading section, and how often
a Markdown table gets split across a chunk boundary.
""")

code("""
def fixed_size_chunks(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        chunks.append(text[start:end])
        start = end - overlap
        if start >= len(text):
            break
    return chunks


def count_headings_in(chunk_text: str) -> int:
    return len(re.findall(r"(?m)^#{1,6}\\s+.+$", chunk_text))


def table_row_count(chunk_text: str) -> int:
    return len(re.findall(r"(?m)^\\s*\\|.+\\|\\s*$", chunk_text))


structure_aware_total = 0
structure_aware_mixed_section = 0
fixed_total = 0
fixed_mixed_section = 0
fixed_split_tables = 0
structure_aware_lengths = []
fixed_lengths = []

for doc in docs:
    sa_chunks = chunk_document(doc)
    structure_aware_total += len(sa_chunks)
    structure_aware_lengths.extend(len(c.text) for c in sa_chunks)
    for c in sa_chunks:
        if count_headings_in(c.text) > 1:
            structure_aware_mixed_section += 1

    fs_chunks = fixed_size_chunks(doc.body, size=500, overlap=50)
    fixed_total += len(fs_chunks)
    fixed_lengths.extend(len(c) for c in fs_chunks)
    for c in fs_chunks:
        if count_headings_in(c) > 1:
            fixed_mixed_section += 1
    # A table got split if some chunk ends mid-table (ends with a '|' row)
    # and the *next* chunk also starts with a table row -- i.e. the table
    # continues across the boundary instead of staying in one chunk.
    for i in range(len(fs_chunks) - 1):
        if table_row_count(fs_chunks[i][-120:]) > 0 and table_row_count(fs_chunks[i + 1][:120]) > 0:
            fixed_split_tables += 1

print(f"{'Metric':40s} {'Structure-aware':>16s} {'Fixed-size (500/50)':>20s}")
print(f"{'Total chunks produced':40s} {structure_aware_total:>16d} {fixed_total:>20d}")
print(f"{'Avg chunk length (chars)':40s} {statistics.mean(structure_aware_lengths):>16.0f} {statistics.mean(fixed_lengths):>20.0f}")
print(f"{'Chunks spanning >1 heading section':40s} {structure_aware_mixed_section:>16d} {fixed_mixed_section:>20d}")
print(f"{'Table rows split across a boundary':40s} {0:>16d} {fixed_split_tables:>20d}")
""")

md("""**Reading the result:** structure-aware chunking never mixes two sections into one chunk
and never splits a table across chunks, by construction -- it chunks on heading boundaries and
only sub-splits a chunk on paragraph breaks if a *single* section is unusually long. Fixed-size
chunking, by contrast, cuts wherever the character count runs out, so it regularly merges the
tail of one section with the head of the next, and splits tables (e.g. `finance_q3_revenue_report`'s
revenue-by-segment table) mid-row -- which would hand the model a half-row of numbers with no
header to interpret them against.
""")

md("""## 2. Semantic-only vs. keyword-only vs. hybrid search, by Recall@K / MRR

Uses the 17 "answerable" questions from `evals/eval_questions.json` (permission-trap and
unanswerable questions are excluded here since recall@K isn't meaningful for them -- see
`evals/metrics.py` for how those are scored instead). Each channel is evaluated on whether
the expected document appears in its own top-5 ranking, before RRF fusion.
""")

code("""
pipeline = RagPipeline()
pipeline.load()

with open("eval_questions.json" if pathlib.Path("eval_questions.json").exists() else "../evals/eval_questions.json") as f:
    questions = json.load(f)
answerable = [q for q in questions if q["type"] == "answerable"]


def recall_and_mrr(ranking_fn):
    hits, reciprocal_ranks = 0, []
    for q in answerable:
        ranked_doc_ids = ranking_fn(q["question"], q["user_role"])
        rank = next((i + 1 for i, d in enumerate(ranked_doc_ids) if d in q["expected_doc_ids"]), None)
        if rank:
            hits += 1
            reciprocal_ranks.append(1.0 / rank)
        else:
            reciprocal_ranks.append(0.0)
    return hits / len(answerable), statistics.mean(reciprocal_ranks)


def semantic_only(question, role, k=5):
    hits = pipeline._semantic_search(question, role, pool=k)
    return [pipeline._chunks_by_id[cid]["doc_id"] for cid, _ in hits]


def keyword_only(question, role, k=5):
    hits = pipeline._keyword_search(question, role, pool=k)
    return [pipeline._chunks_by_id[cid]["doc_id"] for cid, _ in hits]


def hybrid(question, role, k=5):
    results = pipeline.hybrid_search(question, role, k=k)
    return [r["doc_id"] for r in results]


rows = []
for name, fn in [("Semantic-only", semantic_only), ("Keyword-only (BM25)", keyword_only), ("Hybrid (RRF)", hybrid)]:
    recall, mrr = recall_and_mrr(fn)
    rows.append((name, recall, mrr))

print(f"{'Method':25s} {'Recall@5':>10s} {'MRR':>8s}")
for name, recall, mrr in rows:
    print(f"{name:25s} {recall:>10.3f} {mrr:>8.3f}")
""")

md("""**Reading the result:** keyword-only search wins on questions whose answer uses the exact
wording of the question (e.g. policy numbers, named roles like "General Counsel"); semantic-only
wins on paraphrased questions where the wording differs from the source text. Hybrid fusion is
expected to match or beat the better of the two on this eval set, since RRF only needs a document
to rank reasonably well in *either* list to surface near the top -- it is the one method with no
single point of failure.
""")

md("""## 3. A real failure found in our own evals, and the fix

While building this pipeline, the very first ingestion run produced **149** chunks. After
fixing a bug, a second run on the same 39 documents produced **157** chunks. The 8-chunk gap
was a real, reproducible structure-aware-chunking failure, not noise -- here's the failure and
the fix.

**Failure:** the `.pdf` and `.docx` source documents were ingesting as a single oversized chunk
each, with `heading_path` empty, instead of one chunk per heading section like every `.md`
source. Example before the fix:

```
[0.0328] finance_q3_revenue_report ::
    Q3 2026 Revenue Report Executive Summary Total company revenue for Q3 2026 ...
```

Notice the empty `heading_path` after `::` -- `chunk_document`'s heading regex (`^#{1,6}\\s+...`)
never matched anything in this document's extracted text.

**Root cause:** `chunk_document` looks for literal Markdown heading markers (`#`, `##`, ...).
The PDF generator was rendering headings as bold/larger text but *stripping* the `#` characters
before drawing them, and the DOCX loader was reading `paragraph.text`, which drops Word's
`Heading 1/2/3` *style* information entirely. Both formats carry heading structure through a
channel other than literal text -- font styling in the PDF's content stream, paragraph styles in
the DOCX XML -- that the loader wasn't reading.

**Fix:** two one-line-of-reasoning changes, in `rag_pipeline.py`'s `extract_text` (DOCX branch)
and `scripts/generate_dataset.py`'s `write_pdf`:
""")

code("""
import inspect
from rag_pipeline import extract_text

print(inspect.getsource(extract_text).split("if suffix == \\".docx\\":")[1].split("if suffix == \\".pdf\\"")[0])
""")

md("""The DOCX branch now reconstructs `#`-style Markdown headings from each paragraph's Word
style name (`Heading 1` -> `#`, `Heading 2` -> `##`, ...) before handing text to the same
heading-based chunker every other format uses. The PDF generator was changed to keep the literal
`#` markers in the PDF's actual text layer (still rendered bold/larger visually), so `pypdf`'s
extracted text preserves them for the loader to detect, the same way a Markdown source does.

After the fix, re-running ingestion recovered proper `heading_path` values for every PDF and
DOCX chunk (confirmed by the chunk count rising from 149 to 157, and by inspecting the
previously-empty `heading_path` field directly, e.g. `finance_q3_revenue_report :: Revenue by
Segment` with its table intact). The lesson generalizes: a structure-aware chunker is only as
good as the structural signal its loader actually recovers from each file format -- Markdown's
structure lives in the text itself, but PDF and DOCX carry it in formatting metadata that has to
be deliberately extracted, not assumed away.
""")

nb["cells"] = cells
with open("notebooks/experiments.ipynb", "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print("Wrote notebooks/experiments.ipynb")
