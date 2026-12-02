"""Read-only synthetic result adapter. The host supplies trusted access/snapshot.

No authentication, clinical decisions, database, mutations or image analysis.
These types/checks are an adapter contract, not proof of patient authorisation.
"""
from dataclasses import dataclass
import json
from pathlib import Path

INVENTORY=Path(__file__).resolve().parent/'data'/'approved_questions.jsonl'
GRADES={'no_apparent_dr':'No apparent DR','mild_npdr':'Mild NPDR','moderate_npdr':'Moderate NPDR',
        'severe_npdr':'Severe NPDR','pdr':'Proliferative DR'}
REASONS={'missing_image':'No image was stored.', 'unsupported_format':'The file format was not supported.',
         'quality_check_failed':'The image-quality check failed.', 'analysis_failed':'The analysis recorded a processing failure.'}
SCENARIOS={'graded','missing','failed','unknown_reason'}


@dataclass(frozen=True)
class EyeRecord:
    eye: str
    grade: str | None
    assessment_status: str
    reason_code: str | None = None
    explanation_status: str = 'unknown'
    model_version: str = 'FICTIONAL-MODEL-v1'
    assessment_id: str | None = None
    revision: str | None = None


@dataclass(frozen=True)
class RecordSnapshot:
    encounter_id: str
    revision: str
    selected_eye: str
    owner_key: str
    eyes: tuple[EyeRecord,...]
    data_kind: str = 'synthetic'


@dataclass(frozen=True)
class RecordAccess:
    actor_key: str
    encounter_id: str
    permitted_eyes: frozenset[str]


def normalise(question):
    return ' '.join(question.casefold().split()).rstrip('?.!')


APPROVED_ROWS = tuple(json.loads(line) for line in INVENTORY.read_text(encoding='utf-8').splitlines())


def queries():
    result={}
    families = {'stored_eye_grade': 'grade', 'recorded_processing_failure': 'processing_status',
                'recorded_explanation_failure': 'explanation_status'}
    for row in APPROVED_ROWS:
        kind = families.get(row['semantic_group'])
        if kind is None:
            continue
        q=row['question'].casefold()
        eye='left' if 'left eye' in q else 'right' if 'right eye' in q else 'other' if 'other eye' in q or 'opposite eye' in q else None
        result[normalise(q)]=(row['id'],kind,eye)
    # The same bounded grade question must work for either eye. These software
    # variants do not alter the approved training inventory or its labels.
    for question, (query_id, kind, eye) in tuple(result.items()):
        if kind != 'grade' or eye not in {'left', 'right'}:
            continue
        other = 'right' if eye == 'left' else 'left'
        variant = question.replace(f'{eye} eye', f'{other} eye')
        result.setdefault(variant, (f'eye-variant:{query_id}', kind, other))
    return result


QUERIES=queries()


def recognised(question):
    return isinstance(question,str) and normalise(question) in QUERIES


def make_fixture(scenario,eye,actor_key):
    """Only synthetic fixtures, created server-side from bounded demo settings."""
    if scenario not in SCENARIOS or eye not in {'left','right'}:raise ValueError('Unknown demo selection')
    left=EyeRecord('left','moderate_npdr','completed',explanation_status='unavailable')
    right=EyeRecord('right','mild_npdr','completed',explanation_status='available')
    if scenario in {'missing','failed','unknown_reason'}:
        right=EyeRecord('right',None,'unknown')
    if scenario in {'failed','unknown_reason'}:
        left=EyeRecord('left',None,'unable_to_assess','quality_check_failed' if scenario=='failed' else None,'unavailable')
    snapshot=RecordSnapshot('SYNTHETIC-DEMO','fixture-'+scenario+'-v1',eye,actor_key,(left,right))
    return snapshot,RecordAccess(actor_key,snapshot.encounter_id,frozenset({'left','right'}))


def read_record(question,*,snapshot=None,access=None,actor_key=None,expected_revision=None,authorised_encounter_id=None):
    base=dict(sources=[],clinical_use_enabled=False,clinical_validation_status='not_conducted')
    def reply(status,message,**fields):return dict(base,status=status,message=message,**fields)
    task=QUERIES.get(normalise(question)) if isinstance(question,str) else None
    if task is None:return reply('not_available','This stored-result task is not supported.')
    if not isinstance(snapshot,RecordSnapshot) or not isinstance(access,RecordAccess) or not actor_key or not authorised_encounter_id:
        return reply('missing_context','An authorised screening snapshot is needed to read stored information.')
    if (actor_key!=access.actor_key or actor_key!=snapshot.owner_key or snapshot.encounter_id!=access.encounter_id or
        snapshot.encounter_id!=authorised_encounter_id):
        return reply('context_rejected','This screening snapshot is not available to the current demo session.')
    if not expected_revision or expected_revision!=snapshot.revision:
        return reply('context_changed','The screening revision changed. Ask again using the current snapshot.')
    if not isinstance(snapshot.selected_eye,str) or snapshot.selected_eye not in {'left','right'}:
        return reply('clarify','Please select left or right in the screening view.')
    query_id,kind,requested_eye=task
    target=({'left':'right','right':'left'}[snapshot.selected_eye] if requested_eye=='other' else requested_eye or snapshot.selected_eye)
    if not isinstance(access.permitted_eyes,frozenset) or target not in access.permitted_eyes:
        return reply('context_rejected','The requested eye is outside this sessionâ€™s permitted view.')
    if not isinstance(snapshot.eyes,tuple):
        return reply('invalid_record','The stored eye records are inconsistent.')
    records=[r for r in snapshot.eyes if isinstance(r,EyeRecord) and r.eye==target]
    if len(records)!=1:
        return reply('invalid_record','The stored eye record is missing or inconsistent; no result was substituted.')
    record=records[0]
    fictional = snapshot.data_kind == 'synthetic'
    prefix = 'Fictional record' if fictional else 'Stored screening result'
    provenance=dict(encounter_id=snapshot.encounter_id,revision=record.revision or snapshot.revision,eye=target,
                    model_version=record.model_version)
    if record.assessment_id:
        provenance['assessment_id'] = record.assessment_id
    if kind=='grade':
        if record.grade is not None and record.assessment_status != 'completed':
            return reply('invalid_record','The stored grade and assessment status are inconsistent.')
        if record.grade is None:
            text=f'{prefix}. No model grade is stored for the {target} eye. The disease grade is unknown from this record.'
        elif not isinstance(record.grade,str) or record.grade not in GRADES:
            return reply('invalid_record','The stored grade is outside the configured vocabulary.')
        else:
            text=f'{prefix}. The stored model prediction for the {target} eye is {GRADES[record.grade]}.'
            text += ' This is a fictional demonstration value.' if fictional else ' The clinician reviews the model suggestion alongside the original image.'
        fields_used=['grade']
    elif kind == 'processing_status':
        if not isinstance(record.assessment_status,str) or record.assessment_status not in {'failed','unable_to_assess','missing_image'}:
            return reply('not_available','The stored status does not confirm the processing failure described in the question.')
        reason=REASONS.get(record.reason_code if isinstance(record.reason_code,str) else None,'No verified specific reason is available in this snapshot.')
        text=f'{prefix}. The {target}-eye assessment status is {record.assessment_status.replace("_"," ")}. {reason} The severity grade remains unknown.'
        fields_used=['assessment_status','reason_code']
    else:
        if record.explanation_status not in {'unavailable', 'failed'}:
            return reply('not_available', 'The selected record does not confirm a missing explanation.')
        text = (f'{prefix}. The {target}-eye explanation status is {record.explanation_status}. '
                'The stored status gives no verified cause. The grade is a separate field.')
        fields_used = ['explanation_status']
    return reply('synthetic_record' if fictional else 'stored_record',text,
                 data_kind=snapshot.data_kind,intent='RECORDED_RESULT' if kind=='grade' else 'ASSESSMENT_STATUS',
                 record_context=provenance,fields_used=fields_used,question_id=query_id,
                 record_source='Fictional demonstration record.' if fictional else 'Authorised screening assessment.')
