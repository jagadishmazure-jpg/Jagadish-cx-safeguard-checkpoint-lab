import pytest
from cx_safeguard_checkpoint.core import *

KB = sample_knowledge_base()

def test_grounded_answer_passes():
    r = check_grounded_answer("You can reschedule your appointment up to 24 hours before.", ["KB-RESCHED"], KB)
    assert r["grounded"] and r["cited_titles"] == ["Rescheduling policy"]
def test_absent_citation_ungrounded():
    r = check_grounded_answer("You can reschedule your appointment.", [], KB)
    assert not r["grounded"] and any("no citations" in i for i in r["issues"])
def test_fake_citation_rejected():
    r = check_grounded_answer("Reschedule your appointment.", ["KB-FAKE"], KB)
    assert not r["grounded"] and any("not in the knowledge base" in i for i in r["issues"])
def test_unsupported_absolute_claim_blocked():
    r = check_grounded_answer("Reschedule your appointment, guaranteed.", ["KB-RESCHED"], KB)
    assert not r["grounded"]
def test_off_topic_answer_ungrounded():
    r = check_grounded_answer("Our cafeteria serves soup on Tuesdays.", ["KB-RESCHED"], KB)
    assert not r["grounded"]
def test_empty_answer_rejected():
    assert not check_grounded_answer("", ["KB-HOURS"], KB)["grounded"]
def test_allowlisted_action_allowed():
    assert is_action_allowed(KB["KB-RESCHED"], "reschedule_appointment")["allowed"]
def test_non_allowlisted_action_blocked():
    r = is_action_allowed(KB["KB-HOURS"], "issue_refund")
    assert not r["allowed"] and "allowlist" in r["reason"]
def test_absent_action_blocked():
    assert not is_action_allowed(KB["KB-HOURS"], "")["allowed"]
def test_flow_in_order():
    f = TransactionFlow("reschedule")
    for step in FLOW_STEPS:
        assert f.advance(step)["ok"]
    assert f.ready_to_execute and f.next_step is None
def test_flow_cannot_skip_to_execute():
    f = TransactionFlow("payment")
    r = f.advance("execute")
    assert not r["ok"] and "out of order" in r["reason"] and not f.ready_to_execute
def test_flow_cannot_skip_confirmation():
    f = TransactionFlow("booking")
    f.advance("identity"); f.advance("details")
    assert not f.advance("execute")["ok"]
def test_flow_unknown_step_rejected():
    assert not TransactionFlow("x").advance("teleport")["ok"]
def test_payment_requires_identity_and_confirmation():
    assert tool_checkpoint("take_payment", True, True, 80)["allowed"]
    assert not tool_checkpoint("take_payment", False, True, 80)["allowed"]
    assert not tool_checkpoint("take_payment", True, False, 80)["allowed"]
    assert not tool_checkpoint("take_payment")["allowed"]
def test_booking_requires_both_too():
    assert not tool_checkpoint("book_appointment", identity_verified=True)["allowed"]
    assert tool_checkpoint("book_appointment", True, True)["allowed"]
def test_read_only_tool_allowed_without_identity():
    assert tool_checkpoint("lookup_hours")["allowed"]
def test_unknown_tool_blocked_even_with_identity():
    # Bypass attempt: verified + confirmed must not unlock an unknown tool.
    assert not tool_checkpoint("delete_records", True, True)["allowed"]
def test_high_value_needs_human():
    r = tool_checkpoint("take_payment", True, True, 900)
    assert not r["allowed"] and "human approval" in r["reason"]
def test_negative_amount_rejected():
    assert not tool_checkpoint("issue_refund", True, True, -10)["allowed"]
def test_entry_requires_keywords():
    with pytest.raises(ValueError): KnowledgeEntry("KB-X", "Title", (), ("explain_policy",))
def test_block_reason_names_missing_piece():
    r = tool_checkpoint("take_payment", identity_verified=True, confirmed=False)
    assert "confirmation" in r["reason"]
