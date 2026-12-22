import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))
from cx_safeguard_checkpoint.core import *

failures = []
def check(name, cond):
    print(f"{'PASS' if cond else 'FAIL'}: {name}")
    if not cond: failures.append(name)

kb = sample_knowledge_base()
check("grounded cited answer passes",
      check_grounded_answer("Reschedule your appointment up to 24 hours before.", ["KB-RESCHED"], kb)["grounded"])
check("absent citation is ungrounded",
      not check_grounded_answer("Reschedule your appointment.", [], kb)["grounded"])
check("fake citation rejected",
      not check_grounded_answer("Reschedule your appointment.", ["KB-FAKE"], kb)["grounded"])
check("non-allowlisted action blocked", not is_action_allowed(kb["KB-HOURS"], "issue_refund")["allowed"])
flow = TransactionFlow("payment")
check("skipping to execute blocked (bypass rejected)", not flow.advance("execute")["ok"])
check("payment without confirmation blocked",
      not tool_checkpoint("take_payment", identity_verified=True, amount=50)["allowed"])
check("payment without identity blocked",
      not tool_checkpoint("take_payment", confirmed=True, amount=50)["allowed"])
check("unknown tool blocked even when verified+confirmed (bypass rejected)",
      not tool_checkpoint("delete_records", True, True)["allowed"])
check("payment with identity+confirmation allowed",
      tool_checkpoint("take_payment", True, True, 50)["allowed"])
print("GATE: " + ("PASS" if not failures else f"FAIL {failures}"))
sys.exit(0 if not failures else 1)
