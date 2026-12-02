"""Offline research retrieval only; no model, network, authentication or writes.

The host must obtain context and authorisation independently of chat/model text.
This separate module does not change the capstone's existing release gates.
"""
from dataclasses import dataclass
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
from runtime_paths import resource_path

LABELS = {'GRADE_INFORMATION', 'EXPLANATION_INFORMATION', 'RECORDED_RESULT',
          'ASSESSMENT_STATUS', 'WORKFLOW_HELP', 'SYSTEM_SCOPE', 'REFERRAL_REFERENCE', 'UNSUPPORTED'}
VERIFIED = {'research-supported', 'guideline-supported', 'system-verified'}


@dataclass(frozen=True)
class ScreeningContext:
    encounter_id: str
    revision: str
    eye: str
    explanation_status: str


def normalise(text):
    return ' '.join(text.casefold().split()).rstrip('?.!')


class ResearchLibrary:
    def __init__(self, path=None):
        self.bank = json.loads(Path(path or Path(__file__).parent/'data'/'answer_library.json').read_text(encoding='utf-8'))

    def _verified(self, entry):
        if (entry.get('research_retrieval_enabled') is not True or
            entry.get('answer_version') != self.bank.get('release') or
            not isinstance(entry.get('expected_answer'), str) or not entry['expected_answer'].strip() or
            entry.get('clinical_use_enabled') is not False or not entry.get('claims')):
            return False
        used = set()
        for claim in entry['claims']:
            if claim.get('evidence_status') not in VERIFIED or not claim.get('verified_by') or not claim.get('summary'):
                return False
            try:
                date.fromisoformat(claim.get('verified_on', ''))
            except (ValueError, TypeError):
                return False
            refs = claim.get('source_reference', [])
            if not refs:
                return False
            used.update(refs)
        if used != set(entry.get('source_reference', [])):
            return False
        for source_id in used:
            source = self.bank.get('sources', {}).get(source_id)
            if not source or not all(source.get(k) for k in ('title','location','version','checked_on','verified_by','verification_method')):
                # Implementation sources are versioned by a content hash.
                if not source or source.get('kind') != 'implementation' or not all(source.get(k) for k in ('title','location','sha256','checked_on','verified_by','verification_method')):
                    return False
            if source['kind'] == 'implementation':
                try:
                    root = resource_path().resolve()
                    if source.get('application_source') and not getattr(sys, 'frozen', False):
                        root = root.parent
                    path = (root / source['relative_path']).resolve()
                    if not path.is_relative_to(root):
                        return False
                    actual = hashlib.sha256(path.read_bytes()).hexdigest()
                except (OSError, KeyError, TypeError):
                    return False
                if actual != source.get('sha256'):
                    return False
            elif not source.get('url', '').startswith('https://'):
                return False
        return True

    def retrieve(self, question, *, category=None, context=None,
                 authorised_encounter_id=None, expected_revision=None):
        base = dict(clinical_use_enabled=False, clinical_validation_status='not_conducted',
                    sources=[], label='Research demo information; clinical validation not conducted.')
        def fallback(status, message):
            return dict(base, status=status, message=message)
        if not isinstance(question, str) or not question.strip() or len(question)>2000:
            return fallback('clarify','Please ask one short, complete question.')
        if category is not None and category not in LABELS:
            return fallback('invalid_route','The category is not supported.')
        key = normalise(question)
        matches = [e for e in self.bank['entries'] if key in {normalise(q) for q in e['questions']}]
        if len(matches) != 1:
            return fallback('not_available','I cannot match this request to an available source-backed answer. Please ask one supported question.')
        entry = matches[0]
        if category is not None and category != entry['category']:
            return fallback('clarify','The proposed category does not match this question. Please confirm the topic.')
        if not self._verified(entry):
            return fallback('evidence_pending','The evidence or source version for this answer still needs verification.')
        fields = {}
        provenance = {}
        if entry['requires_authorised_context']:
            if not isinstance(context, ScreeningContext) or not authorised_encounter_id:
                return fallback('missing_context','An authorised screening context is needed to check explanation availability.')
            if context.encounter_id != authorised_encounter_id:
                return fallback('context_rejected','This screening context is not authorised.')
            if not expected_revision or context.revision != expected_revision:
                return fallback('context_changed','The screening context changed. Please ask again using the current result.')
            if context.eye not in {'left','right'}:
                return fallback('clarify','Please select the eye in the screening view.')
            if context.explanation_status not in {'unavailable','failed'}:
                return fallback('not_available','The supplied record does not confirm that the explanation is unavailable.')
            fields = dict(eye=context.eye,explanation_status=context.explanation_status)
            provenance = dict(record_context=dict(encounter_id=context.encounter_id,revision=context.revision,eye=context.eye))
        try:
            message = entry['expected_answer'].format(**fields)
        except (KeyError, ValueError):
            return fallback('missing_information','This answer needs information that is not available.')
        return dict(base,status='research_reference',answer_id=entry['id'],answer_version=entry['answer_version'],
                    category=entry['category'],answer_coverage=entry['answer_coverage'],message=message,
                    evidence_status=entry['evidence_status'],
                    sources=[dict(id=s, **{key:value for key,value in self.bank['sources'][s].items()
                                         if key in {'title','authors','publication_year','version','location','url','kind'}})
                             for s in entry['source_reference']],**provenance)
