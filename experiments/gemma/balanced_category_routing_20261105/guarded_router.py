"""Candidate integration only; existing live demos keep their current router.

Gemma can veto a known answer by disagreeing. It cannot create an answer,
choose a different topic, satisfy missing evidence/access, or execute an action.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'research_chat_demo_20261103'))
from conversation import DemoConversation, envelope

LABELS = ('GRADE_INFORMATION', 'EXPLANATION_INFORMATION', 'RECORDED_RESULT',
          'ASSESSMENT_STATUS', 'WORKFLOW_HELP', 'SYSTEM_SCOPE', 'REFERRAL_REFERENCE', 'UNSUPPORTED')
ANSWERED = {'research_reference', 'synthetic_record'}


def guard_response(question, baseline, predictor):
    """Baseline must come from the trusted topic/evidence/access service."""
    if baseline.get('parts'):
        parts = [dict(question=part['question'], **guard_response(
            part['question'], {k: v for k, v in part.items() if k != 'question'}, predictor))
                 for part in baseline['parts']]
        count = sum(part['status'] in ANSWERED for part in parts)
        status = 'answered_parts' if count == len(parts) else 'partial_answer' if count else 'no_parts_answered'
        return envelope(status, 'Each request is shown separately below.', parts=parts,
                        routing={'method': 'guarded_gemma_candidate', 'live_app_enabled': False})
    # Scope, evidence, contextual ambiguity and record access are decided before
    # a model label can affect release. Do not call Gemma for an unavailable task.
    if baseline.get('status') not in ANSWERED:
        return {**baseline, 'routing': {'decision': 'existing_boundary_retained',
                                       'model_called': False, 'live_app_enabled': False}}
    expected = baseline.get('category') or baseline.get('intent')
    try:
        proposal = predictor.predict(baseline.get('resolved_question', question))
    except Exception:
        proposal = None
    if not isinstance(proposal, str) or proposal not in LABELS or expected not in LABELS or proposal != expected:
        # Construct a fresh envelope: no answer text, citation, reference ID,
        # selected record/eye or previous response metadata survives rejection.
        return envelope('clarify', 'I could not match this question reliably. Please choose a specific example question.',
                        routing={'decision': 'category_conflict_or_unavailable',
                                 'model_called': True, 'live_app_enabled': False})
    return {**baseline, 'routing': {'decision': 'category_and_verified_topic_agree',
                                   'category': proposal, 'model_called': True,
                                   'live_app_enabled': False}}


class GuardedConversation:
    def __init__(self, predictor, conversation=None):
        self.predictor = predictor
        self.conversation = conversation or DemoConversation()

    def respond(self, question, **trusted_context):
        baseline = self.conversation.respond(question, **trusted_context)
        guarded = guard_response(question, baseline, self.predictor)
        if baseline.get('status') in ANSWERED and guarded['status'] not in ANSWERED:
            self.conversation.clear()
        return guarded
