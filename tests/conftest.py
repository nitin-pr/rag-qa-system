import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "evals"))

from rag_pipeline import RagPipeline  # noqa: E402

# A tiny, hand-written document set (separate from documents/) so unit tests
# run fast and don't depend on the full 39-document dataset. Covers: a
# normal internal doc, a restricted finance-only doc with a table, and a
# doc with NO metadata header at all (default-deny coverage).
SAMPLE_DOCS = {
    "hr/leave_policy.md": """---
doc_id: hr_leave_policy
title: Leave Policy
department: hr
sensitivity: internal
allowed_roles: employee, manager, hr, exec, intern, finance, engineering, legal, it
last_updated: 2026-01-01
---

# Leave Policy

## Paid Time Off

### Accrual
Employees accrue 20 days of PTO per year.

## Sick Leave
Sick leave is unlimited for absences under 3 days.
""",
    "finance/q3_report.md": """---
doc_id: finance_q3_report
title: Q3 Report
department: finance
sensitivity: restricted
allowed_roles: finance, exec
last_updated: 2026-01-01
---

# Q3 Report

## Revenue
Total revenue was $9.5M.

| Segment | Revenue |
|---|---|
| Enterprise | $6M |
| SMB | $3.5M |
""",
    "legal/unlabeled.md": """# Untitled Policy

## Body
This document has no metadata header at all, so it must default to the
most restrictive access rather than to public.
""",
}


@pytest.fixture(scope="session")
def tiny_pipeline(tmp_path_factory):
    docs_dir = tmp_path_factory.mktemp("documents")
    persist_dir = tmp_path_factory.mktemp("index")
    for rel_path, content in SAMPLE_DOCS.items():
        path = docs_dir / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    pipeline = RagPipeline(documents_dir=docs_dir, persist_dir=persist_dir)
    pipeline.ingest()
    return pipeline
