# CX Safeguard Checkpoint Lab

By Aventure Cloud

## Recruiter summary

Checks that a retrieval-augmented generation (RAG) answer is grounded in cited knowledge-base entries, enforces a per-entry action allowlist, walks a transaction flow in order, and gates sensitive tools so payment or booking requires verified identity plus explicit confirmation. Tool access is described as Model Context Protocol (MCP) style: named tools, checked before every call. Offline, deterministic, standard library only, fictional NorthHarvest Care data. 21 tests.

## Architecture

```mermaid
flowchart LR
  Answer[RAG answer + citations] --> Ground{Grounded in knowledge base?}
  Ground --> Allow{Action on allowlist?}
  Allow --> Flow[Transaction steps in order]
  Flow --> Tool{Tool checkpoint: identity + confirmation}
  Tool --> Execute[Execute or block]
```

## How it works

Core logic lives in `src/cx_safeguard_checkpoint/core.py` as small dataclasses and pure functions. `demo.py` prints a worked example; `eval_gate.py` checks real behaviour including bypass, reject, and absent-input cases and exits non-zero on failure. Knowledge notes are in `knowledge/`.

## Real run output

`python3 demo.py`:

```text
NorthHarvest Care (fictional) safeguard checkpoints
Grounded: {'grounded': True, 'issues': [], 'cited_titles': ['Rescheduling policy']}
Ungrounded: {'grounded': False, 'issues': ["unsupported absolute claim: 'guaranteed'", "unsupported absolute claim: '100% covered'", 'answer shares no keywords with cited entries: likely ungrounded'], 'cited_titles': ['Billing questions']}
Allowlist: {'allowed': False, 'reason': "'issue_refund' is not on the allowlist for KB-HOURS: ['explain_policy']"}
Skip attempt: {'ok': False, 'reason': "step 'execute' out of order: expected 'identity' (skipping is blocked)"}
Step: {'ok': True, 'reason': 'completed identity', 'next_step': 'details'}
Step: {'ok': True, 'reason': 'completed details', 'next_step': 'confirmation'}
Step: {'ok': True, 'reason': 'completed confirmation', 'next_step': 'execute'}
Step: {'ok': True, 'reason': 'completed execute', 'next_step': None}
Payment no confirmation: {'allowed': False, 'reason': 'take_payment blocked: missing explicit customer confirmation'}
Payment checkpoint passed: {'allowed': True, 'reason': 'take_payment passed identity + confirmation checkpoint'}
```

`python3 eval_gate.py`:

```text
PASS: grounded cited answer passes
PASS: absent citation is ungrounded
PASS: fake citation rejected
PASS: non-allowlisted action blocked
PASS: skipping to execute blocked (bypass rejected)
PASS: payment without confirmation blocked
PASS: payment without identity blocked
PASS: unknown tool blocked even when verified+confirmed (bypass rejected)
PASS: payment with identity+confirmation allowed
GATE: PASS
```

## How to run

```bash
python3 demo.py
python3 eval_gate.py
python3 -m pytest -q   # with PYTHONPATH=src, or uv run --with pytest python -m pytest -q
```

## Honest limits

Grounding here is keyword overlap plus citation existence, a deterministic stand-in for retrieval scoring and entailment checks. No real tools are called and nothing is deployed.
