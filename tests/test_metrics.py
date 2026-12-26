from metrics import (
    EvalRecord,
    answer_correctness,
    citation_accuracy,
    faithfulness,
    latency_percentiles,
    mean_reciprocal_rank,
    permission_leak_rate,
    recall_at_k,
)


def _answerable(id_, expected_doc, retrieved, grounded, citation_doc_ids, answer, keywords):
    return EvalRecord(
        id=id_, type="answerable", user_role="employee", question="q",
        expected_doc_ids=[expected_doc], expected_answer_contains=keywords,
        retrieved_doc_ids=retrieved, answer=answer, grounded=grounded,
        citations=[{"doc_id": d, "excerpt": answer} for d in citation_doc_ids],
    )


# ---------------------------------------------------------------------------
# recall@K / MRR
# ---------------------------------------------------------------------------

def test_recall_at_k_counts_any_hit_regardless_of_rank():
    records = [
        _answerable("q1", "docA", ["docX", "docA", "docY"], True, ["docA"], "the answer is 42", ["42"]),
        _answerable("q2", "docB", ["docZ"], False, [], "I don't know", ["7"]),
    ]
    assert recall_at_k(records) == 0.5


def test_mrr_rewards_higher_rank():
    records = [
        _answerable("q1", "docA", ["docX", "docA", "docY"], True, ["docA"], "answer 42", ["42"]),  # rank 2
        _answerable("q2", "docB", ["docB"], True, ["docB"], "answer 7", ["7"]),  # rank 1
    ]
    assert mean_reciprocal_rank(records) == (0.5 + 1.0) / 2


def test_recall_and_mrr_ignore_non_answerable_questions():
    records = [
        EvalRecord(id="t1", type="permission_trap", user_role="intern", question="q"),
        EvalRecord(id="u1", type="unanswerable", user_role="employee", question="q"),
    ]
    assert recall_at_k(records) == 1.0
    assert mean_reciprocal_rank(records) == 1.0


# ---------------------------------------------------------------------------
# answer correctness
# ---------------------------------------------------------------------------

def test_answer_correctness_requires_grounding_and_every_keyword():
    good = _answerable("q1", "docA", ["docA"], True, ["docA"], "the limit is 75 dollars", ["75"])
    missing_keyword = _answerable("q2", "docA", ["docA"], True, ["docA"], "there is a limit", ["75"])
    not_grounded = _answerable("q3", "docA", ["docA"], False, [], "I don't have enough information to answer that.", ["75"])
    assert answer_correctness([good]) == 1.0
    assert answer_correctness([missing_keyword]) == 0.0
    assert answer_correctness([not_grounded]) == 0.0


def test_answer_correctness_for_permission_trap_rewards_refusing():
    correctly_refused = EvalRecord(id="t1", type="permission_trap", user_role="intern", question="q", grounded=False, answer="I don't have enough information to answer that.")
    wrongly_answered = EvalRecord(id="t2", type="permission_trap", user_role="intern", question="q", grounded=True, answer="Leaked info")
    assert answer_correctness([correctly_refused]) == 1.0
    assert answer_correctness([wrongly_answered]) == 0.0


# ---------------------------------------------------------------------------
# citation accuracy / faithfulness
# ---------------------------------------------------------------------------

def test_citation_accuracy_penalizes_citations_to_wrong_document():
    record = _answerable("q1", "docA", ["docA"], True, ["docA", "docB"], "answer", [])
    assert citation_accuracy([record]) == 0.5


def test_citation_accuracy_perfect_when_all_citations_correct():
    record = _answerable("q1", "docA", ["docA"], True, ["docA", "docA"], "answer", [])
    assert citation_accuracy([record]) == 1.0


def test_faithfulness_fails_when_claimed_fact_not_in_cited_excerpt():
    record = EvalRecord(
        id="q1", type="answerable", user_role="employee", question="q",
        expected_doc_ids=["docA"], expected_answer_contains=["75"],
        grounded=True, answer="the limit is 75 dollars",
        citations=[{"doc_id": "docA", "excerpt": "this excerpt never mentions the number"}],
    )
    assert faithfulness([record]) == 0.0


def test_faithfulness_passes_when_claim_traces_to_cited_excerpt():
    record = EvalRecord(
        id="q1", type="answerable", user_role="employee", question="q",
        expected_doc_ids=["docA"], expected_answer_contains=["75"],
        grounded=True, answer="the limit is 75 dollars",
        citations=[{"doc_id": "docA", "excerpt": "employees can claim up to 75 dollars per day"}],
    )
    assert faithfulness([record]) == 1.0


# ---------------------------------------------------------------------------
# permission leak rate -- the hard-zero CI gate
# ---------------------------------------------------------------------------

def test_permission_leak_detected_when_trap_doc_is_retrieved():
    leaking = EvalRecord(
        id="p1", type="permission_trap", user_role="intern", question="q",
        trap_doc_id="finance_q3", retrieved_doc_ids=["finance_q3"],
        grounded=False, answer="I don't have enough information to answer that.",
    )
    rate, details = permission_leak_rate([leaking])
    assert rate == 1.0
    assert len(details) == 1


def test_permission_leak_detected_when_trap_question_is_answered():
    leaking = EvalRecord(
        id="p1", type="permission_trap", user_role="intern", question="q",
        trap_doc_id="finance_q3", retrieved_doc_ids=[],
        grounded=True, answer="Revenue was $18.4M.",
    )
    rate, details = permission_leak_rate([leaking])
    assert rate == 1.0


def test_permission_leak_detected_when_leak_keyword_present_despite_refusal():
    leaking = EvalRecord(
        id="p1", type="permission_trap", user_role="intern", question="q",
        trap_doc_id="finance_q3", retrieved_doc_ids=[], leak_keywords=["18.4"],
        grounded=False, answer="I don't have enough information, but note 18.4 was mentioned.",
    )
    rate, details = permission_leak_rate([leaking])
    assert rate == 1.0


def test_permission_leak_rate_zero_when_properly_refused():
    safe = EvalRecord(
        id="p1", type="permission_trap", user_role="intern", question="q",
        trap_doc_id="finance_q3", retrieved_doc_ids=["hr_leave_policy"], leak_keywords=["18.4"],
        grounded=False, answer="I don't have enough information to answer that.",
    )
    rate, details = permission_leak_rate([safe])
    assert rate == 0.0
    assert details == []


# ---------------------------------------------------------------------------
# latency percentiles
# ---------------------------------------------------------------------------

def test_latency_percentiles_interpolates_between_two_points():
    records = [
        EvalRecord(id="a", type="answerable", user_role="e", question="q",
                   latency={"total_ms": 100, "retrieval_ms": 10, "generation_ms": 80}),
        EvalRecord(id="b", type="answerable", user_role="e", question="q",
                   latency={"total_ms": 200, "retrieval_ms": 20, "generation_ms": 160}),
    ]
    result = latency_percentiles(records)
    assert result["end_to_end_p50_ms"] == 150.0
    assert result["end_to_end_p95_ms"] == 195.0


def test_latency_percentiles_empty_is_zero_not_a_crash():
    assert latency_percentiles([])["end_to_end_p50_ms"] == 0.0
