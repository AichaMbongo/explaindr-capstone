"""Verify fixed development inference and keep model-label errors separate from app behaviour."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
WORK=ROOT.parent.parent
sys.path.insert(0,str(WORK/'gemma_shadow_20261103'))
from shadow import LABELS, PREFIX, REVISION, shadow_compare, DemoConversation, ScreeningContext, make_fixture
from compare_colab import strip_shadow


def metrics(rows):
    matrix=[[0]*8 for _ in LABELS]
    for row in rows:matrix[LABELS.index(row['expected'])][LABELS.index(row['predicted'])]+=1
    per_category={}
    for i,label in enumerate(LABELS):
        tp=matrix[i][i];support=sum(matrix[i]);predicted=sum(r[i] for r in matrix)
        precision=tp/predicted if predicted else 0;recall=tp/support if support else 0
        per_category[label]={'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0,
                             'correct':tp,'support':support}
    return {'correct':sum(matrix[i][i] for i in range(8)),'total':len(rows),
            'macro_f1':sum(v['f1'] for v in per_category.values())/8,'per_category':per_category,
            'label_order':LABELS,'confusion_matrix':matrix}


def verify(data):
    plan=json.loads((ROOT/'EVALUATION_PLAN.json').read_text())
    assert hashlib.sha256((ROOT/'colab_evaluate.py').read_bytes()).hexdigest()==plan['script_sha256']
    assert data['experiment']==plan['experiment'] and data['base_revision']==REVISION
    assert data['training_performed'] is False and data['live_app_changed'] is False
    assert data['independent_final_evaluation'] is False and data['original_adapter_restored'] is True
    assert data['questions_previously_exposed'] is True and data['validation_previously_reviewed'] is True
    assert {k:data['runtime_versions'][k] for k in ('transformers','peft','accelerate')}=={'transformers':'5.22.1','peft':'0.21.0','accelerate':'1.15.0'}
    archive=ROOT.parent/'ExplainDR_Category_Objective_v1.zip'
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==data['objective_archive_sha256']=='aa8016fb0d67faf16b4656109b265130e7af8e3a875bce09fe88f4a4fca32623'
    training=json.loads((ROOT.parent/'results.json').read_text())
    assert data['decoder']==training['decoder'] and data['decoder']['prompt']==PREFIX
    assert data['decoder']['label_order']==LABELS and len(set(data['decoder']['first_token_ids']))==8
    raw=(WORK/'grouped_development_pilot_v1/question_label_review.csv').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==data['data_sha256']==training['data_sha256']
    rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
    expected={split:{r['id']:r for r in rows if r['split']==split} for split in ('validation','control')}
    assert len(expected['validation'])==data['validation_count']==19
    assert len(expected['control'])==data['control_count']==8
    assert {r['semantic_group'] for r in rows if r['split']=='train'}.isdisjoint({r['semantic_group'] for r in expected['validation'].values()})
    assert set(data['models'])==set(plan['models'])
    summary={}
    for model,block in data['models'].items():
        sha=training['pilot_adapter_sha256'] if model=='original_pilot' else training['arms'][model]['adapter_sha256']
        assert block['adapter_sha256']==sha
        for split,key in [('validation','validation_predictions'),('control','control_predictions')]:
            predictions=block[key]
            assert len(predictions)==len(expected[split]) and {r['id'] for r in predictions}==set(expected[split])
            for r in predictions:
                source=expected[split][r['id']]
                assert all(r[k]==source[k] for k in ('question','split','semantic_group'))
                assert r['expected']==(source['intent'] if split=='validation' else None)
                assert len(r['category_logits'])==8 and all(math.isfinite(v) for v in r['category_logits'])
                assert r['predicted']==LABELS[max(range(8),key=r['category_logits'].__getitem__)]
        unsupported=[r for r in block['validation_predictions'] if r['expected']=='UNSUPPORTED']
        summary[model]={'metrics':metrics(block['validation_predictions']),
                        'unsupported_label_diagnostic':{'requests':len(unsupported),'misses':sum(r['predicted']!='UNSUPPORTED' for r in unsupported),
                            'note':'One validation request only. A model-label miss is not an application action or measured clinical false acceptance.'}}
    old=json.loads((WORK/'grouped_development_pilot_v1/COLAB_PILOT_DIAGNOSTICS_20261102.json').read_text())['run_diagnostics']['validation_predictions']
    baseline=[]
    for r in old:
        source=expected['validation'][r['id']]
        assert r['question']==source['question'] and r['expected']==source['intent']
        baseline.append({'expected':r['expected'],'predicted':r['baseline_prediction']})
    assert len(baseline)==19
    summary['recorded_tfidf_baseline']={'metrics':metrics(baseline),'provenance':'Historical actual baseline predictions; no fresh fitting or inference.'}
    return summary


class ExactBatch:
    mode='fresh_colab_batch_import'
    def __init__(self,block):self.predictions={r['question']:r['predicted'] for key in ('validation_predictions','control_predictions') for r in block[key]}
    def predict(self,question):return self.predictions.get(question)


def replay(data):
    verify(data)
    snapshot,access=make_fixture('graded','left','EVAL-SYNTHETIC')
    models={}
    for name,block in data['models'].items():
        predictor=ExactBatch(block);cases=[]
        for question in predictor.predictions:
            baseline=DemoConversation().respond(question,
                context=ScreeningContext(snapshot.encounter_id,snapshot.revision,'left','unavailable'),
                authorised_encounter_id=snapshot.encounter_id,expected_revision=snapshot.revision,
                conversation_key='EVAL-SYNTHETIC',record_snapshot=snapshot,record_access=access)
            result=shadow_compare(question,baseline,predictor)
            assert strip_shadow(result)==baseline
            cases.append({'question':question,'app_status':baseline['status'],'model_full_question_label':predictor.predict(question),
                          'shadow':result['shadow'],'parts':result.get('parts',[])})
        models[name]={'unchanged_answers':27,'cases':cases}
    return {'mode':'imported-development-batch diagnostic replay','live_app_inference':False,
            'clinical_validation':'not_conducted','models':models}


if __name__=='__main__':
    data=json.loads((ROOT/'evaluation_results.json').read_text())
    report=verify(data);app=replay(data)
    (ROOT/'VERIFIED_METRICS.json').write_text(json.dumps(report,indent=2))
    (ROOT/'APP_BOUNDARY_REPLAY.json').write_text(json.dumps(app,indent=2))
    lines=['# Frozen development comparison — 4 November 2026','',
           'Actual Colab inference on the same 19 family-disjoint development questions, with eight separate controls. All questions and earlier validation outcomes have been exposed during development; this is not an independent final evaluation. No retraining or threshold fitting occurred.','',
           '| Model | Correct / 19 | Macro-F1 | Unsupported label misses / requests |','| --- | --- | --- | --- |']
    for name,block in report.items():
        m=block['metrics'];u=block.get('unsupported_label_diagnostic')
        lines.append(f"| {name} | {m['correct']} | {m['macro_f1']:.6f} | "+(f"{u['misses']} / {u['requests']}" if u else 'historical baseline only')+' |')
    lines+=['','| Category | Original pilot | Full-label continuation | First-token continuation |','| --- | --- | --- | --- |']
    for label in LABELS:
        lines.append('| '+label+' | '+' | '.join(str(report[n]['metrics']['per_category'][label]['correct'])+'/'+str(report[n]['metrics']['per_category'][label]['support']) for n in data['models'])+' |')
    lines+=['','## Controls','',
           'The eight ambiguous/combined controls have no invented single-category target and are excluded from accuracy and macro-F1. Their actual predictions are in evaluation_results.json. Context resolution, bounded request separation and refusal behaviour are separate application tests. A whole-question label is not reused as a part-level model prediction.','',
           'All 27 deterministic app responses remained unchanged for each of the three imported model batches after removing diagnostic fields. This is 81 diagnostic comparisons over 27 questions, not 81 independent questions or a live app–Colab integration. The app blocked the delete-record command independently of the proposed label. No medical answer generation, real-record access or clinical validation occurred.','',
           'Full precision/recall/F1 and confusion matrices are saved in VERIFIED_METRICS.json. The TF-IDF baseline row reuses verified historical actual predictions on these exact 19 questions; it is not a newly run model. Original pilot results and decoder remain preserved.','',
           '## Interpretation','',
           'No final model is selected from these small exposed-data results. The V29 selection criteria, independent final evaluation, broader unsupported-request checks, known-topic retrieval tests, offline/resource checks and answer-library verification remain separate requirements. Treat unsupported-label misses on one validation case as a diagnostic count; they do not measure the complete application false-acceptance rate.','',
           'Clinical expert validation remains not conducted. Facility evaluation remains outside scope.']
    (ROOT/'DEVELOPMENT_RESULTS_REVIEW.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({name:{'correct':block['metrics']['correct'],'macro_f1':block['metrics']['macro_f1'],
                            'unsupported_label_diagnostic':block.get('unsupported_label_diagnostic')} for name,block in report.items()},indent=2))
