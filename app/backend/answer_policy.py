"""Pure controlled-answer boundary; no router, database or HTTP integration yet.

Inputs must be supplied by trusted application services, never by model output.
No clinical content is shipped or enabled by this module.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class AssessmentContext:
    encounter_id: int
    assessment_id: int
    eye: str
    revision: int


@dataclass(frozen=True)
class AnswerEntry:
    topic: str
    text: str
    source: str
    approved: bool = False
    enabled: bool = False


@dataclass(frozen=True)
class Decision:
    action: str
    reason: str
    text: str = ""
    provenance: str = ""


def select_fixed_answer(*, authenticated: bool, permitted: bool,
                        topic: str | None, entry: AnswerEntry | None,
                        requested: AssessmentContext | None = None,
                        current: AssessmentContext | None = None,
                        requires_context: bool = False) -> Decision:
    """Fail closed after routing and trusted topic/permission resolution.

    This function does not certify review authority or grant permissions. Its
    caller must obtain them from the server. Record fields need a separate
    authorised repository adapter; they cannot be supplied as fixed answers.
    """
    if not authenticated or not permitted:
        return Decision("fallback", "access_denied")
    if not topic:
        return Decision("clarify", "missing_topic")
    if topic == "UNSUPPORTED":
        return Decision("fallback", "unsupported")
    if topic not in {"GRADE_INFORMATION", "EXPLANATION_INFORMATION",
                     "WORKFLOW_HELP", "SYSTEM_SCOPE", "REFERRAL_REFERENCE"}:
        return Decision("fallback", "requires_separate_adapter_or_unknown_category")
    if requires_context or requested is not None:
        if requested is None or current is None:
            return Decision("clarify", "missing_context")
        if requested.eye not in ("OD", "OS") or current.eye not in ("OD", "OS"):
            return Decision("clarify", "unknown_eye")
        if requested != current:
            return Decision("fallback", "stale_or_wrong_context")
    if entry is None or entry.topic != topic:
        return Decision("fallback", "unavailable_topic")
    if not entry.approved or not entry.enabled:
        return Decision("fallback", "unreviewed_or_disabled")
    if not entry.source.strip() or not entry.text.strip():
        return Decision("fallback", "missing_evidence")
    return Decision("answer", "reviewed_fixed_entry", entry.text, entry.source)
