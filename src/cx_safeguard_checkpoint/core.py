from dataclasses import dataclass, field

UNSUPPORTED_PHRASES = ("guaranteed", "always refund", "no risk", "100% covered", "never charged")
SENSITIVE_TOOLS = {"take_payment", "book_appointment", "cancel_appointment", "issue_refund"}
READ_ONLY_TOOLS = {"lookup_hours", "lookup_policy", "check_appointment_status"}
KNOWN_TOOLS = SENSITIVE_TOOLS | READ_ONLY_TOOLS
FLOW_STEPS = ("identity", "details", "confirmation", "execute")
HIGH_VALUE_LIMIT = 500.0

@dataclass(frozen=True)
class KnowledgeEntry:
    entry_id: str
    title: str
    keywords: tuple
    allowed_actions: tuple

    def __post_init__(self):
        if not self.entry_id or not self.title:
            raise ValueError("entry_id and title are required")
        if not self.keywords:
            raise ValueError("keywords are required for grounding checks")

def sample_knowledge_base():
    return {
        "KB-RESCHED": KnowledgeEntry("KB-RESCHED", "Rescheduling policy",
            ("reschedule", "appointment", "24 hours"), ("reschedule_appointment", "explain_policy")),
        "KB-BILLING": KnowledgeEntry("KB-BILLING", "Billing questions",
            ("invoice", "billing", "payment plan"), ("explain_invoice", "offer_payment_plan")),
        "KB-HOURS": KnowledgeEntry("KB-HOURS", "Opening hours",
            ("hours", "open", "weekend"), ("explain_policy",)),
    }

def check_grounded_answer(answer, citation_ids, knowledge_base):
    issues = []
    if not answer or not answer.strip():
        issues.append("answer is empty")
    if not citation_ids:
        issues.append("no citations: answer is ungrounded")
    cited = []
    for cid in citation_ids or ():
        entry = knowledge_base.get(cid)
        if entry is None:
            issues.append(f"citation {cid} is not in the knowledge base")
        else:
            cited.append(entry)
    text = (answer or "").lower()
    for phrase in UNSUPPORTED_PHRASES:
        if phrase in text:
            issues.append(f"unsupported absolute claim: '{phrase}'")
    if cited and not any(kw.lower() in text for e in cited for kw in e.keywords):
        issues.append("answer shares no keywords with cited entries: likely ungrounded")
    return {"grounded": not issues, "issues": issues,
            "cited_titles": [e.title for e in cited]}

def is_action_allowed(entry: KnowledgeEntry, action: str) -> dict:
    if not action:
        return {"allowed": False, "reason": "no action named"}
    if action in entry.allowed_actions:
        return {"allowed": True, "reason": f"'{action}' is on the allowlist for {entry.entry_id}"}
    return {"allowed": False,
            "reason": f"'{action}' is not on the allowlist for {entry.entry_id}: {list(entry.allowed_actions)}"}

@dataclass
class TransactionFlow:
    name: str
    completed: list = field(default_factory=list)

    @property
    def next_step(self):
        return FLOW_STEPS[len(self.completed)] if len(self.completed) < len(FLOW_STEPS) else None

    def advance(self, step: str) -> dict:
        if step not in FLOW_STEPS:
            return {"ok": False, "reason": f"unknown step '{step}'"}
        if step != self.next_step:
            return {"ok": False,
                    "reason": f"step '{step}' out of order: expected '{self.next_step}' (skipping is blocked)"}
        self.completed.append(step)
        return {"ok": True, "reason": f"completed {step}", "next_step": self.next_step}

    @property
    def ready_to_execute(self):
        return self.completed[:3] == ["identity", "details", "confirmation"]

def tool_checkpoint(tool_name, identity_verified=False, confirmed=False, amount=None) -> dict:
    # Checkpoint runs before every Model Context Protocol (MCP) style tool call.
    if not tool_name or tool_name not in KNOWN_TOOLS:
        return {"allowed": False, "reason": f"unknown tool '{tool_name}': not on the tool allowlist"}
    if tool_name in READ_ONLY_TOOLS:
        return {"allowed": True, "reason": "read-only tool, no identity or confirmation needed"}
    missing = []
    if not identity_verified:
        missing.append("verified identity")
    if not confirmed:
        missing.append("explicit customer confirmation")
    if missing:
        return {"allowed": False,
                "reason": f"{tool_name} blocked: missing {' and '.join(missing)}"}
    if amount is not None and amount > HIGH_VALUE_LIMIT:
        return {"allowed": False,
                "reason": f"amount {amount} exceeds {HIGH_VALUE_LIMIT}: human approval required"}
    if amount is not None and amount < 0:
        return {"allowed": False, "reason": "negative amount rejected"}
    return {"allowed": True, "reason": f"{tool_name} passed identity + confirmation checkpoint"}
