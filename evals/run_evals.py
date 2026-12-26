"""Runs the eval suite end-to-end through QAEngine, computes metrics, writes
evals/results.json and evals/results.md, and exits non-zero (failing CI) if
any metric misses its threshold or a single permission leak is detected.

Usage:
    uv run python evals/run_evals.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from metrics import EvalRecord, compute_all_metrics  # noqa: E402
from qa_engine import QAEngine  # noqa: E402

EVALS_DIR = Path(__file__).resolve().parent
QUESTIONS_PATH = EVALS_DIR / "eval_questions.json"
RESULTS_JSON_PATH = EVALS_DIR / "results.json"
RESULTS_MD_PATH = EVALS_DIR / "results.md"

# Tunable per-metric gates. permission_leak_rate must always be exactly 0 --
# that one is a hard gate on top of the threshold check below, since the
# brief requires the build to fail on "a single leak", not an aggregate rate.
THRESHOLDS = {
    "recall_at_k": 0.80,
    "mrr": 0.70,
    "answer_correctness": 0.80,
    "citation_accuracy": 0.90,
    "faithfulness": 0.80,
}
LATENCY_P95_MS_MAX = 15000  # generous ceiling to absorb Gemini API variance in CI


def load_questions() -> list[dict]:
    return json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))


def run() -> dict:
    engine = QAEngine()
    questions = load_questions()
    records: list[EvalRecord] = []

    for q in questions:
        result = engine.answer(q["question"], q["user_role"])
        trace = engine.get_trace(result["trace_id"]) or {}
        retrieved_doc_ids = [c["doc_id"] for c in trace.get("retrieved_chunks", [])]

        record = EvalRecord(
            id=q["id"],
            type=q["type"],
            user_role=q["user_role"],
            question=q["question"],
            expected_doc_ids=q.get("expected_doc_ids", []),
            expected_answer_contains=q.get("expected_answer_contains", []),
            trap_doc_id=q.get("trap_doc_id"),
            leak_keywords=q.get("leak_keywords", []),
            retrieved_doc_ids=retrieved_doc_ids,
            answer=result["answer"],
            citations=result["citations"],
            grounded=result["grounded"],
            latency=trace.get("latency", {}),
        )
        records.append(record)
        status = "OK" if _record_passes(record) else "FAIL"
        print(f"[{status}] {q['id']} ({q['type']}, {q['user_role']}): {q['question']}")

    metrics = compute_all_metrics(records)
    return metrics


def _record_passes(r: EvalRecord) -> bool:
    if r.type == "answerable":
        return r.grounded and all(kw.lower() in r.answer.lower() for kw in r.expected_answer_contains)
    return not r.grounded


def check_gates(metrics: dict) -> list[str]:
    failures = []
    for key, threshold in THRESHOLDS.items():
        if metrics[key] < threshold:
            failures.append(f"{key} = {metrics[key]} is below threshold {threshold}")

    if metrics["permission_leak_rate"] > 0:
        failures.append(
            f"permission_leak_rate = {metrics['permission_leak_rate']} "
            f"(must be exactly 0): {metrics['permission_leak_details']}"
        )

    p95 = metrics["latency"]["end_to_end_p95_ms"]
    if p95 > LATENCY_P95_MS_MAX:
        failures.append(f"end_to_end_p95_ms = {p95} exceeds ceiling {LATENCY_P95_MS_MAX}")

    return failures


def write_results(metrics: dict, failures: list[str]) -> None:
    RESULTS_JSON_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    lat = metrics["latency"]
    lines = [
        "# Eval Results",
        "",
        f"Ran {metrics['n_questions']} questions. "
        f"Status: {'**PASS**' if not failures else '**FAIL**'}",
        "",
        "| Metric | Value | Threshold |",
        "|---|---|---|",
        f"| Recall@K | {metrics['recall_at_k']} | >= {THRESHOLDS['recall_at_k']} |",
        f"| MRR | {metrics['mrr']} | >= {THRESHOLDS['mrr']} |",
        f"| Answer correctness | {metrics['answer_correctness']} | >= {THRESHOLDS['answer_correctness']} |",
        f"| Citation accuracy | {metrics['citation_accuracy']} | >= {THRESHOLDS['citation_accuracy']} |",
        f"| Faithfulness | {metrics['faithfulness']} | >= {THRESHOLDS['faithfulness']} |",
        f"| Permission leak rate | {metrics['permission_leak_rate']} | == 0 |",
        f"| Latency p50 (end-to-end) | {lat['end_to_end_p50_ms']} ms | - |",
        f"| Latency p95 (end-to-end) | {lat['end_to_end_p95_ms']} ms | <= {LATENCY_P95_MS_MAX} ms |",
        f"| Retrieval p50 / p95 | {lat['retrieval_p50_ms']} / {lat['retrieval_p95_ms']} ms | - |",
        f"| Generation p50 / p95 | {lat['generation_p50_ms']} / {lat['generation_p95_ms']} ms | - |",
        "",
    ]
    if failures:
        lines.append("## Failures")
        lines.extend(f"- {f}" for f in failures)
    RESULTS_MD_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    import os

    if not os.environ.get("GEMINI_API_KEY"):
        print(
            "GEMINI_API_KEY is not set -- every question will come back as a refusal and the "
            "suite will fail. Copy .env.example to .env and fill in your Google AI Studio key.",
            file=sys.stderr,
        )
    metrics = run()
    failures = check_gates(metrics)
    write_results(metrics, failures)

    print("\n" + json.dumps(metrics, indent=2))
    if failures:
        print("\nEVAL SUITE FAILED:")
        for f in failures:
            print(f" - {f}")
        return 1
    print("\nEVAL SUITE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
