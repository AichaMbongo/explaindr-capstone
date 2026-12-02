"""Recalculate the saved eight-category results without loading Gemma or using a GPU."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    work = ROOT / 'experiments/gemma'
    folder = work / 'balanced_category_routing_20261105'
    plan = json.loads((folder / 'EXPERIMENT_PLAN.json').read_text())
    results = json.loads((folder / 'results.json').read_text())
    raw = (work / 'initial_pilot/question_label_review.csv').read_bytes()
    assert hashlib.sha256(raw).hexdigest() == plan['data_sha256'] == results['data_sha256']
    rows = list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
    source = {row['id']: row for row in rows}
    assert len(source) == 108
    train_groups = {r['semantic_group'] for r in rows if r['split'] == 'train'}
    development = [r for r in rows if r['split'] == 'validation']
    assert len(development) == 19 and len([r for r in rows if r['split'] == 'train']) == 81
    assert train_groups.isdisjoint(r['semantic_group'] for r in development)
    for name, expected in plan['script_sha256'].items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == expected
    labels = plan['labels']
    report = {}
    for name, model in [('original', results['baseline']), *results['arms'].items()]:
        predictions = model['predictions']
        assert len(predictions) == 108 and {r['id'] for r in predictions} == set(source)
        for row in predictions:
            expected = source[row['id']]
            assert all(row[k] == expected[k] for k in ('question','split','semantic_group'))
            assert row['expected'] == (expected['intent'] if row['split'] != 'control' else None)
            assert row['predicted'] == labels[max(range(8), key=row['scores'].__getitem__)]
        dev = [r for r in predictions if r['split'] == 'validation']
        f1s = []
        for label in labels:
            tp = sum(r['expected'] == label and r['predicted'] == label for r in dev)
            fp = sum(r['expected'] != label and r['predicted'] == label for r in dev)
            fn = sum(r['expected'] == label and r['predicted'] != label for r in dev)
            f1s.append(2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0)
        f1 = sum(f1s)/8
        correct = sum(r['expected'] == r['predicted'] for r in dev)
        assert correct == model['validation_metrics']['correct']
        assert abs(f1-model['validation_metrics']['macro_f1']) < 1e-12
        if name != 'original':
            assert hashlib.sha256((folder/name/'adapter_model.safetensors').read_bytes()).hexdigest() == model['adapter_sha256']
        report[name] = {'development_correct':correct,'development_total':len(dev),'macro_f1':f1}
    output = {'passed':True,'scope':'Saved predictions and hashes only; no new inference or independent evaluation.',
              'split_counts':{'train':81,'development':19,'unscored_controls':8},'models':report}
    (ROOT/'evidence/saved-experiment-verification.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
    print(json.dumps(output,indent=2))


if __name__ == '__main__':
    main()
