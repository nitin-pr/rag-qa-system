from rag_pipeline import (
    ALL_ROLES,
    SourceDocument,
    chunk_document,
    parse_metadata,
    reciprocal_rank_fusion,
)


# ---------------------------------------------------------------------------
# Metadata parsing / default-deny access control
# ---------------------------------------------------------------------------

def test_parse_metadata_valid_header():
    meta, body = parse_metadata(
        "---\ndoc_id: x\ntitle: X\ndepartment: hr\nsensitivity: internal\n"
        "allowed_roles: employee, hr\nlast_updated: 2026-01-01\n---\n\n# X\nBody text",
        fallback_doc_id="fallback",
    )
    assert meta["doc_id"] == "x"
    assert meta["sensitivity"] == "internal"
    assert meta["allowed_roles"] == ["employee", "hr"]
    assert body.strip().startswith("# X")


def test_parse_metadata_missing_header_defaults_to_most_restrictive():
    meta, _ = parse_metadata("# No header\nJust body text.", fallback_doc_id="fallback_id")
    assert meta["doc_id"] == "fallback_id"
    assert meta["sensitivity"] == "restricted"
    assert meta["allowed_roles"] == ["exec"]


def test_parse_metadata_invalid_sensitivity_value_never_becomes_public():
    meta, _ = parse_metadata(
        "---\nsensitivity: top-secret\nallowed_roles: employee\n---\nbody", fallback_doc_id="d",
    )
    assert meta["sensitivity"] == "restricted"


def test_parse_metadata_unknown_roles_are_dropped_not_kept():
    meta, _ = parse_metadata(
        "---\nallowed_roles: employee, superadmin, hr\n---\nbody", fallback_doc_id="d",
    )
    assert meta["allowed_roles"] == ["employee", "hr"]


def test_parse_metadata_all_roles_invalid_defaults_to_exec_only():
    meta, _ = parse_metadata(
        "---\nallowed_roles: superadmin, nobody\n---\nbody", fallback_doc_id="d",
    )
    assert meta["allowed_roles"] == ["exec"]


def test_all_roles_constant_has_no_duplicates():
    assert len(ALL_ROLES) == len(set(ALL_ROLES))


# ---------------------------------------------------------------------------
# Structure-aware chunking
# ---------------------------------------------------------------------------

def _doc(body: str, doc_id: str = "d1") -> SourceDocument:
    return SourceDocument(
        doc_id=doc_id, title="Doc", department="hr", sensitivity="internal",
        allowed_roles=["employee"], last_updated="2026-01-01", body=body, source_path="x.md",
    )


def test_chunk_document_builds_nested_heading_path():
    body = (
        "# Doc Title\n\n"
        "## Section A\n\n"
        "### Sub A1\n"
        "Text under sub a1.\n\n"
        "## Section B\n"
        "Text under section b.\n"
    )
    chunks = chunk_document(_doc(body))
    paths = [c.heading_path for c in chunks]
    assert "Section A > Sub A1" in paths
    assert "Section B" in paths
    # The document's own H1 title is a boundary, not part of any path.
    assert all("Doc Title" not in p for p in paths)


def test_chunk_document_keeps_table_intact_in_one_chunk():
    body = (
        "# Doc\n\n## Revenue\n"
        "| Segment | Revenue |\n|---|---|\n| Enterprise | $6M |\n| SMB | $3.5M |\n"
    )
    chunks = chunk_document(_doc(body))
    revenue_chunk = next(c for c in chunks if c.heading_path == "Revenue")
    assert "Enterprise" in revenue_chunk.text
    assert "SMB" in revenue_chunk.text
    assert revenue_chunk.text.count("|") >= 8


def test_chunk_ids_are_sequential_per_document():
    body = "# Doc\n\n## A\nTextA\n\n## B\nTextB\n"
    chunks = chunk_document(_doc(body, doc_id="my_doc"))
    assert [c.chunk_id for c in chunks] == ["my_doc:1", "my_doc:2"]


def test_long_section_splits_on_paragraph_boundary_not_mid_word():
    paragraph = "Sentence. " * 40
    body = f"# Doc\n\n## Section\n{paragraph}\n\n{paragraph}\n\n{paragraph}\n"
    chunks = chunk_document(_doc(body), max_chars=200)
    assert len(chunks) > 1
    for c in chunks:
        text = c.text.rstrip()
        assert text != ""
        assert text.endswith(".")  # every piece ends on a full sentence/paragraph


def test_short_section_is_never_split():
    body = "# Doc\n\n## Section\nOne short paragraph.\n"
    chunks = chunk_document(_doc(body), max_chars=1400)
    assert len(chunks) == 1


# ---------------------------------------------------------------------------
# Reciprocal rank fusion
# ---------------------------------------------------------------------------

def test_rrf_prefers_items_ranked_highly_in_both_lists():
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["b", "a", "d"]], rrf_k=60)
    ranked_ids = [cid for cid, _ in fused]
    assert ranked_ids.index("a") < ranked_ids.index("c")
    assert ranked_ids.index("b") < ranked_ids.index("d")


def test_rrf_scores_are_monotonically_non_increasing():
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["c", "a", "b"]], rrf_k=60)
    scores = [s for _, s in fused]
    assert scores == sorted(scores, reverse=True)


# ---------------------------------------------------------------------------
# Integration: permission-aware hybrid search (the critical safety property)
# ---------------------------------------------------------------------------

def test_hybrid_search_lets_authorized_role_see_restricted_doc(tiny_pipeline):
    results = tiny_pipeline.hybrid_search("What was Q3 revenue?", "finance", k=5)
    assert any(r["doc_id"] == "finance_q3_report" for r in results)


def test_hybrid_search_never_leaks_restricted_doc_to_unauthorized_role(tiny_pipeline):
    results = tiny_pipeline.hybrid_search("What was Q3 revenue?", "employee", k=5)
    assert all(r["doc_id"] != "finance_q3_report" for r in results)


def test_hybrid_search_denies_default_deny_document_to_ordinary_roles(tiny_pipeline):
    # "unlabeled" has no metadata header at all -> defaults to exec-only.
    employee_results = tiny_pipeline.hybrid_search(
        "untitled policy with no header defaults restrictive", "employee", k=10
    )
    assert all(r["doc_id"] != "unlabeled" for r in employee_results)

    exec_results = tiny_pipeline.hybrid_search(
        "untitled policy with no header defaults restrictive", "exec", k=10
    )
    assert any(r["doc_id"] == "unlabeled" for r in exec_results)


def test_hybrid_search_finds_relevant_internal_doc_for_any_staff_role(tiny_pipeline):
    results = tiny_pipeline.hybrid_search("How many days of PTO do employees accrue?", "intern", k=5)
    assert any(r["doc_id"] == "hr_leave_policy" for r in results)
