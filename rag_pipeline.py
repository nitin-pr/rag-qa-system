"""Document ingestion, structure-aware chunking, embeddings, and hybrid
(BM25 + semantic) retrieval with role-based access control.

Turns a folder of company documents (PDF, DOCX, TXT/MD) into a searchable,
access-controlled index backed by ChromaDB (semantic) and BM25 (keyword).

CLI:
    uv run python rag_pipeline.py ingest
    uv run python rag_pipeline.py search "What is the daily meal limit?" --role employee
"""

from __future__ import annotations

import argparse
import json
import pickle
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

import chromadb
import docx
import pypdf
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

# ---------------------------------------------------------------------------
# Access control schema
# ---------------------------------------------------------------------------

ALL_ROLES = [
    "employee", "manager", "finance", "hr", "engineering",
    "legal", "it", "exec", "intern",
]
VALID_SENSITIVITY = {"public", "internal", "confidential", "restricted"}
# A document with no declared access rules defaults to the most restrictive
# setting (restricted, exec-only) -- never public.
DEFAULT_SENSITIVITY = "restricted"
DEFAULT_ALLOWED_ROLES = ("exec",)

EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

PROJECT_ROOT = Path(__file__).resolve().parent
DOCUMENTS_DIR = PROJECT_ROOT / "documents"
PERSIST_DIR = PROJECT_ROOT / ".index"
CHROMA_DIR = PERSIST_DIR / "chroma"
BM25_PATH = PERSIST_DIR / "bm25_index.pkl"
CHUNKS_PATH = PERSIST_DIR / "chunks.json"

COLLECTION_NAME = "company_docs"

MAX_CHUNK_CHARS = 1400  # sections longer than this are sub-split on paragraph breaks
CANDIDATE_POOL = 20     # chunks pulled per channel before fusion
TOP_K = 5
RRF_K = 60              # reciprocal rank fusion constant


# ---------------------------------------------------------------------------
# Loading: PDF / DOCX / TXT / MD -> raw text
# ---------------------------------------------------------------------------

def extract_text(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in {".md", ".txt"}:
        return path.read_text(encoding="utf-8")
    if suffix == ".docx":
        document = docx.Document(str(path))
        lines = []
        for p in document.paragraphs:
            style = (p.style.name or "") if p.style else ""
            match = re.match(r"Heading (\d)", style)
            if match:
                level = min(int(match.group(1)), 6)
                lines.append(f"{'#' * level} {p.text}")
            else:
                lines.append(p.text)
        return "\n".join(lines)
    if suffix == ".pdf":
        reader = pypdf.PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    raise ValueError(f"Unsupported file type: {suffix}")


# ---------------------------------------------------------------------------
# Metadata header parsing (same convention across every file type)
# ---------------------------------------------------------------------------

_HEADER_RE = re.compile(r"^-{3,}\s*\n(.*?)\n-{3,}\s*\n?", re.DOTALL)


def parse_metadata(raw_text: str, fallback_doc_id: str) -> tuple[dict, str]:
    """Parses the leading '---\\nkey: value...\\n---' metadata block.

    Returns (metadata, body). Missing or invalid access fields default to
    the most restrictive setting rather than to public.
    """
    stripped = raw_text.lstrip()
    match = _HEADER_RE.match(stripped)
    raw_meta: dict[str, str] = {}
    body = stripped
    if match:
        header_block = match.group(1)
        body = stripped[match.end():]
        for line in header_block.splitlines():
            if ":" not in line:
                continue
            key, _, value = line.partition(":")
            raw_meta[key.strip().lower()] = value.strip()

    sensitivity = raw_meta.get("sensitivity", "").lower()
    if sensitivity not in VALID_SENSITIVITY:
        sensitivity = DEFAULT_SENSITIVITY

    roles_raw = raw_meta.get("allowed_roles", "")
    allowed_roles = [r.strip() for r in roles_raw.split(",") if r.strip()]
    allowed_roles = [r for r in allowed_roles if r in ALL_ROLES]
    if not allowed_roles:
        # No declared (valid) access rule at all -> most restrictive default.
        allowed_roles = list(DEFAULT_ALLOWED_ROLES)
        if sensitivity not in VALID_SENSITIVITY:
            sensitivity = DEFAULT_SENSITIVITY

    metadata = {
        "doc_id": raw_meta.get("doc_id") or fallback_doc_id,
        "title": raw_meta.get("title") or fallback_doc_id,
        "department": raw_meta.get("department", "unknown"),
        "sensitivity": sensitivity,
        "allowed_roles": allowed_roles,
        "last_updated": raw_meta.get("last_updated", "unknown"),
    }
    return metadata, body


@dataclass
class SourceDocument:
    doc_id: str
    title: str
    department: str
    sensitivity: str
    allowed_roles: list[str]
    last_updated: str
    body: str
    source_path: str


def load_documents(documents_dir: Path = DOCUMENTS_DIR) -> list[SourceDocument]:
    docs: list[SourceDocument] = []
    for path in sorted(documents_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".md", ".txt", ".docx", ".pdf"}:
            continue
        raw_text = extract_text(path)
        meta, body = parse_metadata(raw_text, fallback_doc_id=path.stem)
        docs.append(SourceDocument(
            doc_id=meta["doc_id"],
            title=meta["title"],
            department=meta["department"],
            sensitivity=meta["sensitivity"],
            allowed_roles=meta["allowed_roles"],
            last_updated=meta["last_updated"],
            body=body,
            source_path=str(path.relative_to(documents_dir.parent)),
        ))
    return docs


# ---------------------------------------------------------------------------
# Structure-aware chunking
# ---------------------------------------------------------------------------

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    department: str
    sensitivity: str
    allowed_roles: list[str]
    last_updated: str
    heading_path: str
    text: str
    source_path: str


def _split_long_section(text: str, max_chars: int) -> list[str]:
    """Splits an over-long section on paragraph (blank-line) boundaries,
    never mid-sentence, so a section only fragments when it genuinely has
    to; short sections (the common case here) pass through untouched."""
    if len(text) <= max_chars:
        return [text]
    paragraphs = [p for p in text.split("\n\n") if p.strip()]
    pieces: list[str] = []
    current = ""
    for para in paragraphs:
        candidate = f"{current}\n\n{para}" if current else para
        if len(candidate) > max_chars and current:
            pieces.append(current)
            current = para
        else:
            current = candidate
    if current:
        pieces.append(current)
    return pieces or [text]


def chunk_document(doc: SourceDocument, max_chars: int = MAX_CHUNK_CHARS) -> list[Chunk]:
    """Chunks by heading structure: each leaf section (a heading plus the
    text under it, up to the next heading of equal or higher level) becomes
    one chunk, tagged with its full heading path (e.g. "Travel Policy >
    Meals"). The document's own H1 title is used as a section boundary but
    excluded from the path, since doc title is already carried in metadata.
    Tables (lines starting with '|') are never split out of their section.
    """
    lines = doc.body.split("\n")

    sections: list[tuple[str, str]] = []  # (heading_path, text)
    path_stack: list[tuple[int, str]] = []  # (level, title), level>=2 only
    buffer: list[str] = []

    def current_path() -> str:
        return " > ".join(title for _, title in path_stack)

    def flush():
        text = "\n".join(buffer).strip()
        if text:
            sections.append((current_path(), text))
        buffer.clear()

    for line in lines:
        heading_match = _HEADING_RE.match(line.strip())
        if heading_match:
            flush()
            level = len(heading_match.group(1))
            title = heading_match.group(2).strip()
            if level == 1:
                # Document title: a boundary, not part of the heading path.
                path_stack = []
            else:
                path_stack = [(lv, t) for lv, t in path_stack if lv < level]
                path_stack.append((level, title))
        else:
            buffer.append(line)
    flush()

    if not sections:
        sections = [("", doc.body.strip())]

    chunks: list[Chunk] = []
    counter = 0
    for heading_path, text in sections:
        for piece in _split_long_section(text, max_chars):
            counter += 1
            chunks.append(Chunk(
                chunk_id=f"{doc.doc_id}:{counter}",
                doc_id=doc.doc_id,
                title=doc.title,
                department=doc.department,
                sensitivity=doc.sensitivity,
                allowed_roles=list(doc.allowed_roles),
                last_updated=doc.last_updated,
                heading_path=heading_path,
                text=piece,
                source_path=doc.source_path,
            ))
    return chunks


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


# ---------------------------------------------------------------------------
# Pipeline: ingestion + hybrid, permission-filtered retrieval
# ---------------------------------------------------------------------------

class RagPipeline:
    def __init__(
        self,
        documents_dir: Path = DOCUMENTS_DIR,
        persist_dir: Path = PERSIST_DIR,
        embedding_model_name: str = EMBEDDING_MODEL_NAME,
    ):
        self.documents_dir = documents_dir
        self.persist_dir = persist_dir
        self.chroma_dir = persist_dir / "chroma"
        self.bm25_path = persist_dir / "bm25_index.pkl"
        self.chunks_path = persist_dir / "chunks.json"
        self._embedder: SentenceTransformer | None = None
        self._embedding_model_name = embedding_model_name
        self._client = None
        self._collection = None
        self._bm25 = None
        self._bm25_chunk_ids: list[str] = []
        self._tokenized_corpus: list[list[str]] = []
        self._chunks_by_id: dict[str, dict] = {}
        self._cross_encoder = None

    @property
    def embedder(self) -> SentenceTransformer:
        if self._embedder is None:
            self._embedder = SentenceTransformer(self._embedding_model_name)
        return self._embedder

    # ---- ingestion ----

    def ingest(self) -> int:
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        documents = load_documents(self.documents_dir)
        all_chunks: list[Chunk] = []
        for doc in documents:
            all_chunks.extend(chunk_document(doc))

        if not all_chunks:
            raise RuntimeError(f"No documents found under {self.documents_dir}")

        embed_inputs = [f"{c.title}\n{c.heading_path}\n{c.text}" for c in all_chunks]
        embeddings = self.embedder.encode(
            embed_inputs, show_progress_bar=True, normalize_embeddings=True
        ).tolist()

        client = chromadb.PersistentClient(path=str(self.chroma_dir))
        try:
            client.delete_collection(COLLECTION_NAME)
        except Exception:
            pass
        collection = client.create_collection(
            COLLECTION_NAME, metadata={"hnsw:space": "cosine"}
        )

        ids = [c.chunk_id for c in all_chunks]
        metadatas = []
        for c in all_chunks:
            md = {
                "doc_id": c.doc_id,
                "title": c.title,
                "department": c.department,
                "sensitivity": c.sensitivity,
                "last_updated": c.last_updated,
                "heading_path": c.heading_path,
                "source_path": c.source_path,
            }
            for role in ALL_ROLES:
                md[f"role_{role}"] = role in c.allowed_roles
            metadatas.append(md)
        documents_text = [c.text for c in all_chunks]

        BATCH = 200
        for i in range(0, len(ids), BATCH):
            collection.add(
                ids=ids[i:i + BATCH],
                embeddings=embeddings[i:i + BATCH],
                metadatas=metadatas[i:i + BATCH],
                documents=documents_text[i:i + BATCH],
            )

        tokenized_corpus = [_tokenize(c.text) for c in all_chunks]
        bm25 = BM25Okapi(tokenized_corpus)
        with open(self.bm25_path, "wb") as f:
            pickle.dump({
                "bm25": bm25,
                "chunk_ids": ids,
                "tokenized_corpus": tokenized_corpus,
            }, f)

        chunks_payload = {c.chunk_id: asdict(c) for c in all_chunks}
        self.chunks_path.write_text(
            json.dumps(chunks_payload, indent=2), encoding="utf-8"
        )

        self._collection = collection
        self._bm25 = bm25
        self._bm25_chunk_ids = ids
        self._tokenized_corpus = tokenized_corpus
        self._chunks_by_id = chunks_payload
        return len(all_chunks)

    # ---- loading a previously built index ----

    def load(self) -> None:
        if self._collection is None:
            client = chromadb.PersistentClient(path=str(self.chroma_dir))
            self._collection = client.get_collection(COLLECTION_NAME)
        if self._bm25 is None:
            with open(self.bm25_path, "rb") as f:
                payload = pickle.load(f)
            self._bm25 = payload["bm25"]
            self._bm25_chunk_ids = payload["chunk_ids"]
            self._tokenized_corpus = payload["tokenized_corpus"]
        if not self._chunks_by_id:
            self._chunks_by_id = json.loads(self.chunks_path.read_text(encoding="utf-8"))

    # ---- retrieval ----

    def _semantic_search(self, query: str, user_role: str, pool: int) -> list[tuple[str, float]]:
        query_embedding = self.embedder.encode([query], normalize_embeddings=True).tolist()[0]
        where = {f"role_{user_role}": True} if user_role in ALL_ROLES else {"role_intern": True}
        result = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=pool,
            where=where,
        )
        ids = result["ids"][0] if result["ids"] else []
        distances = result["distances"][0] if result.get("distances") else []
        # cosine distance -> similarity score in [0, 1] (approx, for tracing only)
        scores = [max(0.0, 1.0 - d / 2.0) for d in distances]
        return list(zip(ids, scores))

    def _keyword_search(self, query: str, user_role: str, pool: int) -> list[tuple[str, float]]:
        allowed_ids = {
            cid for cid, c in self._chunks_by_id.items()
            if user_role in c["allowed_roles"]
        }
        if not allowed_ids:
            return []
        filtered_ids = [cid for cid in self._bm25_chunk_ids if cid in allowed_ids]
        filtered_tokens = [
            self._tokenized_corpus[self._bm25_chunk_ids.index(cid)] for cid in filtered_ids
        ]
        if not filtered_tokens:
            return []
        local_bm25 = BM25Okapi(filtered_tokens)
        scores = local_bm25.get_scores(_tokenize(query))
        ranked = sorted(zip(filtered_ids, scores), key=lambda x: -x[1])
        return ranked[:pool]

    def hybrid_search(
        self,
        query: str,
        user_role: str,
        k: int = TOP_K,
        candidate_pool: int = CANDIDATE_POOL,
        rerank: bool = False,
    ) -> list[dict]:
        """Permission-aware hybrid search: the access filter is applied
        inside both the semantic (Chroma `where`) and keyword (pre-filtered
        BM25 corpus) retrieval queries, before any text is fused or
        returned -- a role with no access to a chunk never has it scored
        against, let alone returned."""
        self.load()

        semantic_hits = self._semantic_search(query, user_role, candidate_pool)
        keyword_hits = self._keyword_search(query, user_role, candidate_pool)

        semantic_scores = dict(semantic_hits)
        keyword_scores = dict(keyword_hits)

        semantic_ranking = [cid for cid, _ in semantic_hits]
        keyword_ranking = [cid for cid, _ in keyword_hits]
        fused = reciprocal_rank_fusion([semantic_ranking, keyword_ranking], rrf_k=RRF_K)

        results = []
        for chunk_id, fused_score in fused[: max(k, candidate_pool if rerank else k)]:
            chunk = self._chunks_by_id[chunk_id]
            results.append({
                "chunk_id": chunk_id,
                "doc_id": chunk["doc_id"],
                "title": chunk["title"],
                "heading_path": chunk["heading_path"],
                "text": chunk["text"],
                "source_path": chunk["source_path"],
                "sensitivity": chunk["sensitivity"],
                "semantic_score": round(semantic_scores.get(chunk_id, 0.0), 4),
                "keyword_score": round(float(keyword_scores.get(chunk_id, 0.0)), 4),
                "fused_score": round(fused_score, 4),
            })

        if rerank and results:
            results = self._rerank(query, results)

        return results[:k]

    def _rerank(self, query: str, results: list[dict]) -> list[dict]:
        from sentence_transformers import CrossEncoder

        if self._cross_encoder is None:
            self._cross_encoder = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        pairs = [(query, r["text"]) for r in results]
        scores = self._cross_encoder.predict(pairs)
        for r, s in zip(results, scores):
            r["rerank_score"] = round(float(s), 4)
        results.sort(key=lambda r: -r["rerank_score"])
        return results


def reciprocal_rank_fusion(
    rankings: list[list[str]], rrf_k: int = RRF_K
) -> list[tuple[str, float]]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (rrf_k + rank)
    return sorted(scores.items(), key=lambda item: -item[1])


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="RAG ingestion and hybrid retrieval")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("ingest", help="Ingest documents/ into the index")

    search_parser = sub.add_parser("search", help="Run a hybrid, permission-filtered search")
    search_parser.add_argument("query")
    search_parser.add_argument("--role", default="employee", choices=ALL_ROLES)
    search_parser.add_argument("--k", type=int, default=TOP_K)
    search_parser.add_argument("--rerank", action="store_true")

    args = parser.parse_args()

    if args.command == "ingest":
        pipeline = RagPipeline()
        n = pipeline.ingest()
        print(f"Ingested {n} chunks into {CHROMA_DIR}")
    elif args.command == "search":
        pipeline = RagPipeline()
        results = pipeline.hybrid_search(args.query, args.role, k=args.k, rerank=args.rerank)
        for r in results:
            print(f"[{r['fused_score']:.4f}] {r['doc_id']} :: {r['heading_path']}")
            print(f"    {r['text'][:160].replace(chr(10), ' ')}...")


if __name__ == "__main__":
    main()
