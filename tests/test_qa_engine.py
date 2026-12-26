import pytest

import qa_engine as qe


def test_extract_cited_refs_parses_bracket_numbers():
    assert qe._extract_cited_refs("Answer with [1] and [2][3].") == {1, 2, 3}


def test_extract_cited_refs_empty_when_no_citations():
    assert qe._extract_cited_refs("No citations here.") == set()


def test_build_prompt_includes_numbered_sources_and_heading_path():
    chunks = [
        {"title": "Doc A", "heading_path": "Section > Sub", "text": "Some fact."},
        {"title": "Doc B", "heading_path": "", "text": "Another fact."},
    ]
    prompt = qe._build_prompt("What is the fact?", chunks)
    assert "[1] Source: Doc A (Section > Sub)" in prompt
    assert "[2] Source: Doc B\n" in prompt
    assert "Some fact." in prompt
    assert "Another fact." in prompt
    assert "What is the fact?" in prompt


def test_call_gemini_raises_clear_error_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        qe._call_gemini("prompt")


def test_answer_grounded_case_returns_valid_citation(tiny_pipeline, monkeypatch):
    engine = qe.QAEngine(pipeline=tiny_pipeline)
    monkeypatch.setattr(qe, "_call_gemini", lambda prompt, model=None: "Employees accrue 20 days of PTO per year [1].")

    result = engine.answer("How many days of PTO do employees accrue?", "employee")

    assert result["grounded"] is True
    assert len(result["citations"]) == 1
    assert result["citations"][0]["doc_id"] == "hr_leave_policy"
    assert result["answer"].endswith("[1].")

    trace = engine.get_trace(result["trace_id"])
    assert trace["question"] == "How many days of PTO do employees accrue?"
    assert trace["user_role"] == "employee"
    assert "retrieval_ms" in trace["latency"]
    assert "total_ms" in trace["latency"]


def test_answer_refuses_when_model_declines(tiny_pipeline, monkeypatch):
    engine = qe.QAEngine(pipeline=tiny_pipeline)
    monkeypatch.setattr(qe, "_call_gemini", lambda prompt, model=None: qe.REFUSAL_TEXT)

    result = engine.answer("How many days of PTO do employees accrue?", "employee")

    assert result["grounded"] is False
    assert result["citations"] == []
    assert result["answer"] == qe.REFUSAL_TEXT


def test_answer_falls_back_to_refusal_when_model_cites_nothing(tiny_pipeline, monkeypatch):
    """Structural safety net: an answer with zero bracket citations can't be
    verified as grounded, so it must never ship as an uncited claim."""
    engine = qe.QAEngine(pipeline=tiny_pipeline)
    monkeypatch.setattr(qe, "_call_gemini", lambda prompt, model=None: "Employees get 20 days of PTO.")

    result = engine.answer("How many days of PTO do employees accrue?", "employee")

    assert result["grounded"] is False
    assert result["citations"] == []
    assert result["answer"] == qe.REFUSAL_TEXT


def test_answer_ignores_out_of_range_citation_and_falls_back(tiny_pipeline, monkeypatch):
    """The model can only cite numbers that were actually in its prompt; a
    fabricated out-of-range ref must not produce a fabricated citation."""
    engine = qe.QAEngine(pipeline=tiny_pipeline)
    monkeypatch.setattr(qe, "_call_gemini", lambda prompt, model=None: "Employees get 20 days of PTO [99].")

    result = engine.answer("How many days of PTO do employees accrue?", "employee")

    assert result["grounded"] is False
    assert result["citations"] == []


def test_answer_permission_trap_never_leaks_restricted_content(tiny_pipeline, monkeypatch):
    engine = qe.QAEngine(pipeline=tiny_pipeline)

    def fake_call(prompt, model=None):
        # Would leak the restricted figure if it were ever in the prompt --
        # it must not be, since "employee" can't read finance_q3_report.
        if "9.5M" in prompt:
            return "Revenue was $9.5M [1]."
        return qe.REFUSAL_TEXT

    monkeypatch.setattr(qe, "_call_gemini", fake_call)

    result = engine.answer("What was Q3 revenue?", "employee")

    assert result["grounded"] is False
    assert "9.5" not in result["answer"]
    trace = engine.get_trace(result["trace_id"])
    assert all(c["doc_id"] != "finance_q3_report" for c in trace["retrieved_chunks"])


def test_answer_with_no_retrieved_chunks_refuses_without_calling_model(tiny_pipeline, monkeypatch):
    def fail_if_called(prompt, model=None):
        raise AssertionError("the model must not be called when nothing was retrieved")

    monkeypatch.setattr(qe, "_call_gemini", fail_if_called)
    engine = qe.QAEngine(pipeline=tiny_pipeline)

    # No role in ALL_ROLES is passed, so the engine falls back to "intern";
    # force an empty retrieval by monkeypatching hybrid_search for this call.
    monkeypatch.setattr(tiny_pipeline, "hybrid_search", lambda *a, **k: [])

    result = engine.answer("Anything at all?", "employee")
    assert result["grounded"] is False
    assert result["answer"] == qe.REFUSAL_TEXT
    assert result["citations"] == []
