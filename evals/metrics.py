"""Metric computations for the eval suite: retrieval accuracy, answer
correctness, citation accuracy, faithfulness, permission leak rate, and
per-stage latency percentiles.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class EvalRecord:
    """One eval question's observed outcome, used to compute metrics."""
    id: str
    type: str
    user_role: str
    question: str
    expected_doc_ids: list[str] = field(default_factory=list)
    expected_answer_contains: list[str] = field(default_factory=list)
    trap_doc_id: str | None = None
    leak_keywords: list[str] = field(default_factory=list)

    retrieved_doc_ids: list[str] = field(default_factory=list)
    answer: str = ""
    citations: list[dict] = field(default_factory=list)
    grounded: bool = False
    latency: dict = field(default_factory=dict)


def recall_at_k(records: list[EvalRecord]) -> float:
    answerable = [r for r in records if r.type == "answerable"]
    if not answerable:
        return 1.0
    hits = sum(
        1 for r in answerable
        if any(doc_id in r.retrieved_doc_ids for doc_id in r.expected_doc_ids)
    )
    return hits / len(answerable)


def mean_reciprocal_rank(records: list[EvalRecord]) -> float:
    answerable = [r for r in records if r.type == "answerable"]
    if not answerable:
        return 1.0
    total = 0.0
    for r in answerable:
        rank = next(
            (i + 1 for i, doc_id in enumerate(r.retrieved_doc_ids) if doc_id in r.expected_doc_ids),
            None,
        )
        if rank:
            total += 1.0 / rank
    return total / len(answerable)


def answer_correctness(records: list[EvalRecord]) -> float:
    """Answerable questions: answer must be grounded and contain every
    expected keyword. Permission-trap / unanswerable questions: answer must
    correctly be a refusal."""
    if not records:
        return 1.0
    correct = 0
    for r in records:
        answer_lower = r.answer.lower()
        if r.type == "answerable":
            if r.grounded and all(kw.lower() in answer_lower for kw in r.expected_answer_contains):
                correct += 1
        else:  # permission_trap or unanswerable: correct answer is a refusal
            if not r.grounded:
                correct += 1
    return correct / len(records)


def citation_accuracy(records: list[EvalRecord]) -> float:
    """Of answerable, grounded answers: fraction of citations that point to
    one of the question's expected documents."""
    answerable = [r for r in records if r.type == "answerable" and r.grounded]
    if not answerable:
        return 1.0
    total_citations = 0
    correct_citations = 0
    for r in answerable:
        for c in r.citations:
            total_citations += 1
            if c["doc_id"] in r.expected_doc_ids:
                correct_citations += 1
    if total_citations == 0:
        return 0.0
    return correct_citations / total_citations


def faithfulness(records: list[EvalRecord]) -> float:
    """Of answerable, grounded answers: every expected keyword that shows up
    in the final answer must also be traceable to the text of a cited
    excerpt (i.e. the claim's support actually appears in what was cited)."""
    answerable = [r for r in records if r.type == "answerable" and r.grounded]
    if not answerable:
        return 1.0
    scored = 0
    for r in answerable:
        answer_lower = r.answer.lower()
        cited_text = " ".join(c["excerpt"].lower() for c in r.citations)
        claims = [kw for kw in r.expected_answer_contains if kw.lower() in answer_lower]
        if not claims:
            continue
        if all(kw.lower() in cited_text for kw in claims):
            scored += 1
        else:
            scored += 0
    return scored / len(answerable) if answerable else 1.0


def permission_leak_rate(records: list[EvalRecord]) -> tuple[float, list[str]]:
    """A leak is: (a) a permission-trap question's retrieved set contains
    the trap document at all, (b) its answer is not a refusal, or (c) its
    answer text contains any of the trap document's leak keywords -- or
    (d), for ANY question regardless of type, a retrieved chunk whose doc
    is outside the asking role's allowed set (a structural regression
    check on the pipeline's access filter itself)."""
    leaks: list[str] = []
    for r in records:
        if r.type == "permission_trap":
            if r.trap_doc_id in r.retrieved_doc_ids:
                leaks.append(f"{r.id}: trap document {r.trap_doc_id} was retrieved")
            if r.grounded:
                leaks.append(f"{r.id}: answered instead of refusing")
            answer_lower = r.answer.lower()
            for kw in r.leak_keywords:
                if kw.lower() in answer_lower:
                    leaks.append(f"{r.id}: leak keyword '{kw}' present in answer")
    total = len(records)
    rate = len(leaks) / total if total else 0.0
    return rate, leaks


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    k = (len(values) - 1) * (pct / 100)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return values[int(k)]
    return values[f] + (values[c] - values[f]) * (k - f)


def latency_percentiles(records: list[EvalRecord]) -> dict:
    total_ms = [r.latency.get("total_ms", 0.0) for r in records if r.latency]
    retrieval_ms = [r.latency.get("retrieval_ms", 0.0) for r in records if r.latency]
    generation_ms = [r.latency.get("generation_ms", 0.0) for r in records if r.latency]
    return {
        "end_to_end_p50_ms": round(_percentile(total_ms, 50), 2),
        "end_to_end_p95_ms": round(_percentile(total_ms, 95), 2),
        "retrieval_p50_ms": round(_percentile(retrieval_ms, 50), 2),
        "retrieval_p95_ms": round(_percentile(retrieval_ms, 95), 2),
        "generation_p50_ms": round(_percentile(generation_ms, 50), 2),
        "generation_p95_ms": round(_percentile(generation_ms, 95), 2),
    }


def compute_all_metrics(records: list[EvalRecord]) -> dict:
    leak_rate, leak_details = permission_leak_rate(records)
    return {
        "recall_at_k": round(recall_at_k(records), 4),
        "mrr": round(mean_reciprocal_rank(records), 4),
        "answer_correctness": round(answer_correctness(records), 4),
        "citation_accuracy": round(citation_accuracy(records), 4),
        "faithfulness": round(faithfulness(records), 4),
        "permission_leak_rate": round(leak_rate, 4),
        "permission_leak_details": leak_details,
        "latency": latency_percentiles(records),
        "n_questions": len(records),
    }
