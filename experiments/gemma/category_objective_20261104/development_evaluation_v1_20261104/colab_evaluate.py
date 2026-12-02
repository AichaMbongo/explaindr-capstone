# Development evaluation only: fixed 19 validation questions + 8 separate controls.
import csv, hashlib, json, math, zipfile
from pathlib import Path
from datetime import datetime, timezone
import torch
import transformers, peft, accelerate
from safetensors.torch import load, load_file
from peft import get_peft_model_state_dict, set_peft_model_state_dict

EVAL_NAME='category_continuation_development_evaluation_v1'
EVAL_PATH=Path('/content/category_continuation_dev_eval_v1.json')
assert not EVAL_PATH.exists(), 'Preserve the existing evaluation; use an explicitly versioned new attempt.'
assert transformers.__version__=='5.22.1' and peft.__version__=='0.21.0' and accelerate.__version__=='1.15.0'
assert REVISION=='dcc83ea841ab6100d6b47a070329e1ba4cf78752'
archive=Path('/content/ExplainDR_Category_Objective_v1.zip')
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='aa8016fb0d67faf16b4656109b265130e7af8e3a875bce09fe88f4a4fca32623'
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    saved_run=json.loads(z.read('results.json'))
    arm_states={}
    for arm in ('full_label_control','first_token_objective'):
        raw_state=z.read(arm+'/adapter_model.safetensors')
        assert hashlib.sha256(raw_state).hexdigest()==saved_run['arms'][arm]['adapter_sha256']
        arm_states[arm]=load(raw_state)
        assert json.loads(z.read(arm+'/decoder.json'))==saved_run['decoder']
decoder=saved_run['decoder']
eval_labels=decoder['label_order'];eval_first_ids=decoder['first_token_ids'];eval_prefix=decoder['prompt']
assert len(eval_labels)==len(set(eval_first_ids))==8
assert [tokenizer.encode(label,add_special_tokens=False)[0] for label in eval_labels]==eval_first_ids
raw=(RESTORE/'reviewed_data.csv').read_bytes()
assert hashlib.sha256(raw).hexdigest()==saved_run['data_sha256']=='70f15249ea87eaf764ccccc0a686b4d0b6e3e180304a8bd68a52dbf2a88f85d0'
all_rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
validation=[r for r in all_rows if r['split']=='validation']
controls=[r for r in all_rows if r['split']=='control']
train_families={r['semantic_group'] for r in all_rows if r['split']=='train'}
assert len(validation)==19 and len(controls)==8
assert train_families.isdisjoint({r['semantic_group'] for r in validation})
pilot_file=RESTORE/'adapter/adapter_model.safetensors'
pilot_state=load_file(str(pilot_file))
assert hashlib.sha256(pilot_file.read_bytes()).hexdigest()==saved_run['pilot_adapter_sha256']
for parameter in model.parameters():parameter.requires_grad_(False)
model.eval();model.config.use_cache=False

def install_state(state):
    set_peft_model_state_dict(model,state)
    actual=get_peft_model_state_dict(model)
    assert set(actual)==set(state)
    assert all(torch.equal(v.detach().cpu().to(state[k].dtype),state[k]) for k,v in actual.items())

@torch.inference_mode()
def score_row(row):
    prefix=tokenizer.apply_chat_template([{'role':'user','content':eval_prefix+row['question']}],tokenize=True,add_generation_prompt=True,return_dict=False)
    assert len(prefix)<=384
    ids=torch.tensor([prefix],device='cuda')
    output=model(input_ids=ids,attention_mask=torch.ones_like(ids))
    scores=output.logits[0,-1,eval_first_ids].float()
    logits=[float(v) for v in scores]
    assert all(math.isfinite(v) for v in logits)
    predicted=eval_labels[int(scores.argmax())]
    return {'id':row['id'],'question':row['question'],'split':row['split'],'semantic_group':row['semantic_group'],
            'expected':row['intent'] if row['split']=='validation' else None,'predicted':predicted,
            'category_logits':logits,'score_note':'Uncalibrated logits; not answer confidence.'}

models={}
try:
    for name,state in [('original_pilot',pilot_state),*arm_states.items()]:
        install_state(state)
        predictions=[score_row(r) for r in validation]
        challenges=[score_row(r) for r in controls]
        models[name]={'validation_predictions':predictions,'control_predictions':challenges,
                      'adapter_sha256':saved_run['pilot_adapter_sha256'] if name=='original_pilot' else saved_run['arms'][name]['adapter_sha256']}
        print(name,sum(r['expected']==r['predicted'] for r in predictions),'/19 correct',flush=True)
finally:
    install_state(pilot_state)
    model.eval()
evaluation={'experiment':EVAL_NAME,'created_utc':datetime.now(timezone.utc).isoformat(),'base_revision':REVISION,
            'data_sha256':saved_run['data_sha256'],'objective_archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
            'decoder':decoder,'models':models,'validation_count':19,'control_count':8,
            'training_performed':False,'original_adapter_restored':True,'independent_final_evaluation':False,
            'questions_previously_exposed':True,'validation_previously_reviewed':True,'live_app_changed':False,
            'runtime_versions':{name:module.__version__ for name,module in [('torch',torch),('transformers',transformers),('peft',peft),('accelerate',accelerate)]}}
EVAL_PATH.write_text(json.dumps(evaluation,indent=2))
print('DEVELOPMENT_EVAL_BEGIN')
print(json.dumps(evaluation))
print('DEVELOPMENT_EVAL_END')
