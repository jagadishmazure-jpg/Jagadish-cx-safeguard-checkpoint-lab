import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))
from cx_safeguard_checkpoint.core import *

kb = sample_knowledge_base()
print("NorthHarvest Care (fictional) safeguard checkpoints")
print("Grounded:", check_grounded_answer(
    "You can reschedule your appointment up to 24 hours before.", ["KB-RESCHED"], kb))
print("Ungrounded:", check_grounded_answer(
    "Your treatment is 100% covered, guaranteed.", ["KB-BILLING"], kb))
print("Allowlist:", is_action_allowed(kb["KB-HOURS"], "issue_refund"))
flow = TransactionFlow("reschedule")
print("Skip attempt:", flow.advance("execute"))
for step in FLOW_STEPS:
    print("Step:", flow.advance(step))
print("Payment no confirmation:", tool_checkpoint("take_payment", identity_verified=True, amount=80))
print("Payment checkpoint passed:", tool_checkpoint("take_payment", True, True, 80))
