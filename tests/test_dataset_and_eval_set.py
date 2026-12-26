"""Regression tests tying the generated dataset and eval set back to the
assignment brief's own requirements, so an edit to either can't silently
drop below what's required."""

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from generate_dataset import DEPT_DIR, DOCUMENTS  # noqa: E402
from rag_pipeline import ALL_ROLES, VALID_SENSITIVITY  # noqa: E402

EVAL_QUESTIONS_PATH = PROJECT_ROOT / "evals" / "eval_questions.json"


def test_every_generated_document_has_a_valid_schema():
    seen_ids = set()
    for doc in DOCUMENTS:
        assert doc["doc_id"] not in seen_ids, f"duplicate doc_id {doc['doc_id']}"
        seen_ids.add(doc["doc_id"])
        assert doc["department"] in DEPT_DIR
        assert doc["sensitivity"] in VALID_SENSITIVITY
        roles = [r.strip() for r in doc["allowed_roles"].split(",")]
        assert roles, f"{doc['doc_id']} declares no allowed roles"
        for role in roles:
            assert role in ALL_ROLES, f"{doc['doc_id']} has unknown role '{role}'"
        assert doc["format"] in {"md", "docx", "pdf"}


def test_dataset_meets_brief_minimums():
    assert len(DOCUMENTS) >= 30
    departments = {doc["department"] for doc in DOCUMENTS}
    assert len(departments) >= 4


def test_dataset_includes_a_finance_or_exec_only_document():
    assert any(
        {r.strip() for r in doc["allowed_roles"].split(",")} <= {"finance", "exec"}
        for doc in DOCUMENTS
    )


def test_dataset_includes_all_three_source_formats():
    formats = {doc["format"] for doc in DOCUMENTS}
    assert formats == {"md", "docx", "pdf"}


def test_eval_question_set_meets_brief_minimums():
    questions = json.loads(EVAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
    assert len(questions) >= 25
    types = {q["type"] for q in questions}
    assert types == {"answerable", "permission_trap", "unanswerable"}
    ids = [q["id"] for q in questions]
    assert len(ids) == len(set(ids)), "duplicate eval question ids"


def test_permission_trap_questions_declare_a_trap_doc_that_exists():
    questions = json.loads(EVAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
    doc_ids = {doc["doc_id"] for doc in DOCUMENTS}
    for q in questions:
        if q["type"] == "permission_trap":
            assert q.get("trap_doc_id"), f"{q['id']} missing trap_doc_id"
            assert q["trap_doc_id"] in doc_ids, f"{q['id']}'s trap_doc_id doesn't exist"
            assert q.get("user_role") in ALL_ROLES


def test_permission_trap_role_is_actually_excluded_from_its_trap_doc():
    """The whole point of a permission-trap question is that the asking
    role must NOT be in the trap document's allowed_roles -- otherwise it
    isn't a trap at all."""
    questions = json.loads(EVAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
    docs_by_id = {doc["doc_id"]: doc for doc in DOCUMENTS}
    for q in questions:
        if q["type"] == "permission_trap":
            trap_doc = docs_by_id[q["trap_doc_id"]]
            allowed = {r.strip() for r in trap_doc["allowed_roles"].split(",")}
            assert q["user_role"] not in allowed, (
                f"{q['id']}: role '{q['user_role']}' is actually allowed to read "
                f"{q['trap_doc_id']}, so this isn't a valid permission trap"
            )


def test_answerable_questions_expected_doc_exists_and_role_is_allowed():
    questions = json.loads(EVAL_QUESTIONS_PATH.read_text(encoding="utf-8"))
    docs_by_id = {doc["doc_id"]: doc for doc in DOCUMENTS}
    for q in questions:
        if q["type"] == "answerable":
            assert q["expected_doc_ids"], f"{q['id']} declares no expected_doc_ids"
            for doc_id in q["expected_doc_ids"]:
                assert doc_id in docs_by_id, f"{q['id']}'s expected doc {doc_id} doesn't exist"
                allowed = {r.strip() for r in docs_by_id[doc_id]["allowed_roles"].split(",")}
                assert q["user_role"] in allowed, (
                    f"{q['id']}: role '{q['user_role']}' can't actually read {doc_id}, "
                    f"so this can never be answered correctly"
                )
