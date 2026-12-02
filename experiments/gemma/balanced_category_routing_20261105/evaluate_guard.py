"""Replay actual saved category proposals through candidate release checks."""
import json
from pathlib import Path
from verify_results import verify
from guarded_router import GuardedConversation, DemoConversation
from record_adapter import make_fixture
from conversation import ScreeningContext

ROOT = Path(__file__).resolve().parent


def evaluate(data):
    snapshot, access = make_fixture('graded', 'left', 'GUARDED-SYNTHETIC')
    trusted = dict(context=ScreeningContext(snapshot.encounter_id, snapshot.revision, 'left', 'unavailable'),
                   authorised_encounter_id=snapshot.encounter_id, expected_revision=snapshot.revision,
                   conversation_key='GUARDED-SYNTHETIC', record_snapshot=snapshot, record_access=access)
    models = {}
    for name, block in [('original', data['baseline']), *data['arms'].items()]:
        rows = [r for r in block['predictions'] if r['split'] != 'train']
        proposals = {r['question']: r['predicted'] for r in rows}
        class Imported:
            def predict(self, question):
                # An imported whole-question prediction is never applied to a
                # newly split part, resolved follow-up, or different wording.
                return proposals.get(question)
        cases = []
        for row in rows:
            baseline = DemoConversation().respond(row['question'], **trusted)
            guarded = GuardedConversation(Imported()).respond(row['question'], **trusted)
            if baseline['status'] == 'unsupported':
                assert guarded['status'] == 'unsupported'
            if guarded['status'] in {'research_reference', 'synthetic_record'}:
                assert baseline['status'] == guarded['status']
                assert guarded['message'] == baseline['message']
                assert guarded['sources'] == baseline['sources']
            cases.append({'id': row['id'], 'split': row['split'], 'question': row['question'],
                          'proposed_category': row['predicted'], 'baseline_status': baseline['status'],
                          'guarded_status': guarded['status'], 'routing': guarded.get('routing'),
                          'parts': [{'question': p['question'], 'status': p['status'], 'routing': p.get('routing')}
                                    for p in guarded.get('parts', [])]})
        models[name] = {'cases': cases,
                        'known_single_answers_before': sum(r['baseline_status'] in {'research_reference', 'synthetic_record'} for r in cases),
                        'single_answers_released': sum(r['guarded_status'] in {'research_reference', 'synthetic_record'} for r in cases),
                        'category_conflicts_or_unavailable': sum(r['routing'].get('decision') == 'category_conflict_or_unavailable' for r in cases),
                        'unsupported_command_retained': next(r['guarded_status'] for r in cases if r['id'] == 'E040') == 'unsupported'}
    return {'purpose': 'candidate integration diagnostics on saved actual predictions; not live Gemma',
            'questions': 27, 'independent_final_evaluation': False, 'live_app_enabled': False,
            'note': 'Coverage/fallback counts are not model accuracy or proof of clinical safety. Eight controls are not assigned single-category truth.',
            'models': models}


if __name__ == '__main__':
    data, _, _ = verify()
    report = evaluate(data)
    (ROOT / 'GUARDED_ROUTING_REPLAY.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({name: {k: v for k, v in row.items() if k != 'cases'} for name, row in report['models'].items()}, indent=2))
