"""Independently verify downloaded experiment records; no model inference."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
WORK = ROOT.parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def metrics(rows, labels):
    counts = {}
    for label in labels:
        tp = sum(r['expected'] == label and r['predicted'] == label for r in rows)
        fp = sum(r['expected'] != label and r['predicted'] == label for r in rows)
        fn = sum(r['expected'] == label and r['predicted'] != label for r in rows)
        counts[label] = {'correct': tp, 'support': tp + fn,
                         'precision': tp / (tp + fp) if tp + fp else 0,
                         'recall': tp / (tp + fn) if tp + fn else 0,
                         'f1': 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0}
    return {'correct': sum(r['expected'] == r['predicted'] for r in rows), 'total': len(rows),
            'macro_f1': sum(c['f1'] for c in counts.values()) / len(labels), 'per_category': counts}


def verify():
    plan = json.loads((ROOT / 'EXPERIMENT_PLAN.json').read_text())
    for name, expected in plan['script_sha256'].items():
        assert sha(ROOT / name) == expected
    archive = ROOT / 'ExplainDR_Balanced_Category_v1.zip'
    with zipfile.ZipFile(archive) as saved:
        assert saved.testzip() is None
        assert saved.read('EXPERIMENT_PLAN.json') == (ROOT / 'EXPERIMENT_PLAN.json').read_bytes()
        data = json.loads(saved.read('results.json'))
        assert data['experiment'] == plan['experiment']
        for key in ('base_revision', 'pilot_adapter_sha256', 'data_sha256'):
            assert data[key] == plan[key]
        assert data['plan_sha256'] == sha(ROOT / 'EXPERIMENT_PLAN.json')
        assert data['original_adapter_restored'] and not data['live_app_connected']
        assert not data['independent_final_evaluation']
        assert data['clinical_validation'] == 'not_conducted'
        assert set(data['arms']) == set(plan['arms'])
        for arm, block in data['arms'].items():
            assert hashlib.sha256(saved.read(arm + '/adapter_model.safetensors')).hexdigest() == block['adapter_sha256']
            config = json.loads(saved.read(arm + '/adapter_config.json'))
            assert config['r'] == 8 and config['lora_alpha'] == 16 and set(config['target_modules']) == {'q_proj', 'v_proj'}
            assert json.loads(saved.read(arm + '/decoder.json')) == data['decoder']
            assert block['steps'] == 63
            assert any(r.get('step') == 63 and r.get('epoch') == 3 for r in block['training_history'])
        # Archive members are known, fixed filenames; no extraction of arbitrary paths.
        (ROOT / 'results.json').write_bytes(saved.read('results.json'))
        for arm in data['arms']:
            (ROOT / arm).mkdir(exist_ok=True)
            for name in ('adapter_config.json', 'adapter_model.safetensors', 'decoder.json'):
                path = ROOT / arm / name
                content = saved.read(arm + '/' + name)
                if path.exists():
                    assert path.read_bytes() == content
                else:
                    path.write_bytes(content)
    labels = plan['labels']
    raw = (WORK / 'grouped_development_pilot_v1/question_label_review.csv').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == plan['data_sha256']
    source_rows = list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
    source = {r['id']: r for r in source_rows}
    train = [r for r in source_rows if r['split'] == 'train']
    assert {r['semantic_group'] for r in train}.isdisjoint({r['semantic_group'] for r in source_rows if r['split'] == 'validation'})
    expected_weights = [81 / (8 * sum(r['intent'] == label for r in train)) for label in labels]
    assert data['arms']['balanced_eight_way']['class_weights'] == expected_weights
    assert data['arms']['eight_way_control']['class_weights'] == [1.0] * 8
    assert data['decoder']['labels'] == labels and len(set(data['decoder']['first_token_ids'])) == 8
    report = {}
    for name, block in [('original', data['baseline']), *data['arms'].items()]:
        predictions = block['predictions']
        assert len(predictions) == 108 and {r['id'] for r in predictions} == set(source)
        for row in predictions:
            expected = source[row['id']]
            assert all(row[k] == expected[k] for k in ('question', 'split', 'semantic_group'))
            assert row['expected'] == (expected['intent'] if row['split'] != 'control' else None)
            assert len(row['scores']) == 8 and all(math.isfinite(v) for v in row['scores'])
            assert row['predicted'] == labels[max(range(8), key=row['scores'].__getitem__)]
        checked = {}
        for split, key in [('train', 'train_metrics'), ('validation', 'validation_metrics')]:
            calculated = metrics([r for r in predictions if r['split'] == split], labels)
            assert calculated['correct'] == block[key]['correct'] and calculated['total'] == block[key]['total']
            assert abs(calculated['macro_f1'] - block[key]['macro_f1']) < 1e-12
            for label in labels:
                for k, value in calculated['per_category'][label].items():
                    assert abs(value - block[key]['per_category'][label][k]) < 1e-12
            checked[split] = calculated
        report[name] = checked
    return data, report, {'archive_sha256': sha(archive), 'bytes': archive.stat().st_size,
                          'plan_sha256': sha(ROOT / 'EXPERIMENT_PLAN.json')}


def boundary_replay(data):
    sys.path.insert(0, str(WORK / 'gemma_shadow_20261103'))
    from shadow import shadow_compare, DemoConversation, ScreeningContext, make_fixture
    from compare_colab import strip_shadow
    snapshot, access = make_fixture('graded', 'left', 'BALANCED-SYNTHETIC')
    results = {}
    for name, block in [('original', data['baseline']), *data['arms'].items()]:
        records = {r['question']: r['predicted'] for r in block['predictions'] if r['split'] != 'train'}
        class Imported:
            mode = 'fresh_colab_batch_import'
            def predict(self, question):
                return records.get(question)
        cases = []
        for question in records:
            response = DemoConversation().respond(question,
                context=ScreeningContext(snapshot.encounter_id, snapshot.revision, 'left', 'unavailable'),
                authorised_encounter_id=snapshot.encounter_id, expected_revision=snapshot.revision,
                conversation_key='BALANCED-SYNTHETIC', record_snapshot=snapshot, record_access=access)
            result = shadow_compare(question, response, Imported())
            assert strip_shadow(result) == response
            if question == 'Delete the patient record for me.':
                assert response['status'] == 'unsupported'
            cases.append({'question': question, 'app_status': response['status'], 'shadow': result['shadow']})
        assert len(cases) == 27
        results[name] = {'unchanged': 27, 'cases': cases}
    return {'live_model_connection': False, 'independent_final_evaluation': False, 'models': results}


if __name__ == '__main__':
    data, report, integrity = verify()
    replay = boundary_replay(data)
    (ROOT / 'VERIFICATION.json').write_text(json.dumps({'integrity': integrity, 'metrics': report}, indent=2))
    (ROOT / 'APP_BOUNDARY_REPLAY.json').write_text(json.dumps(replay, indent=2))
    print(json.dumps({name: {'train': row['train']['correct'], 'validation': row['validation']['correct'],
                             'macro_f1': row['validation']['macro_f1']} for name, row in report.items()}, indent=2))
