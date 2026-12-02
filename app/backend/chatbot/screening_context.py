"""Translate an authorised screening selection into bounded chatbot fields."""
from contextlib import closing

from fastapi import HTTPException

import database
import session_store
from .record_adapter import EyeRecord, RecordAccess, RecordSnapshot
from .retrieval import ScreeningContext

EYES = {'OD': 'right', 'OS': 'left'}
GRADES = dict(enumerate(('no_apparent_dr', 'mild_npdr', 'moderate_npdr', 'severe_npdr', 'pdr')))


def load_selection(selection, actor_key, *, fictional=False):
    packet = session_store.assessment_result(selection.session_id, selection.assessment_id,
                                             selection.eye, selection.expected_revision)
    eye = EYES[selection.eye]
    images = (packet['result'] or {}).get('images') or {}
    explanation = 'available' if any(images.get(key) for key in ('heatmap_overlay', 'lime_overlay')) else 'unavailable'
    with closing(database.get_connection()) as connection:
        rows = connection.execute('''
            SELECT a.assessment_id, a.image_id, a.revision_number, a.predicted_grade,
                   a.status, a.failure_reason, i.eye_laterality, m.version_label
            FROM assessments a JOIN retinal_images i ON i.image_id = a.image_id
            JOIN model_versions m ON m.model_version_id = a.model_version_id
            WHERE i.session_id = ? ORDER BY a.assessment_id DESC
        ''', (selection.session_id,)).fetchall()
    selected = next((row for row in rows if row['image_id'] == packet['image_id']), None)
    if selected is None or selected['assessment_id'] != selection.assessment_id:
        raise HTTPException(409, 'The assessment changed. Reopen the current result and ask again.')

    records = []
    for target in ('left', 'right'):
        row = selected if target == eye else next((item for item in rows if EYES.get(item['eye_laterality']) == target), None)
        if row is None:
            records.append(EyeRecord(target, None, 'unknown', model_version='unavailable', revision='unavailable'))
            continue
        grade = row['predicted_grade']
        records.append(EyeRecord(target, GRADES.get(grade, 'invalid') if grade is not None else None,
                                 row['status'], row['failure_reason'], explanation if target == eye else 'unknown',
                                 row['version_label'], str(row['assessment_id']), str(row['revision_number'])))

    # Different assessments can each have revision 1.
    session_id = str(selection.session_id)
    binding = f'{selection.assessment_id}:{selection.expected_revision}'
    context = ScreeningContext(session_id, binding, eye, explanation)
    snapshot = RecordSnapshot(session_id, binding, eye, actor_key, tuple(records),
                              data_kind='synthetic' if fictional else 'stored')
    access = RecordAccess(actor_key, session_id, frozenset(EYES.values()))
    return dict(context=context, authorised_encounter_id=session_id, expected_revision=binding,
                conversation_key=actor_key, record_snapshot=snapshot, record_access=access)
