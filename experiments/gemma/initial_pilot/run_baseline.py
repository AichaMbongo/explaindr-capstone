from pathlib import Path
from collections import Counter
import csv,hashlib,json,platform,time,importlib.metadata
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report,confusion_matrix,f1_score

p=Path(__file__).resolve().parent
manifest=json.loads((p/'pilot_partition_manifest.json').read_text(encoding='utf-8'))
raw=(p/'question_label_review.csv').read_bytes()
assert hashlib.sha256(raw).hexdigest()==manifest['csv_sha256']
rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
train=[r for r in rows if r['split']=='train'];dev=[r for r in rows if r['split']=='validation']
assert {r['semantic_group'] for r in train}.isdisjoint({r['semantic_group'] for r in dev})
assert [r['id'] for r in train]==manifest['train_ids']
assert [r['id'] for r in dev]==manifest['validation_ids']
labels=sorted({r['intent'] for r in train})
assert len(labels)==8 and set(labels)=={r['intent'] for r in dev}
assert all(r['label_approved']=='true' and r['reviewer'] for r in train+dev)
model=make_pipeline(TfidfVectorizer(ngram_range=(1,2)),LogisticRegression(max_iter=1000,random_state=42))
start=time.perf_counter();model.fit([r['question'] for r in train],[r['intent'] for r in train]);seconds=time.perf_counter()-start
pred=model.predict([r['question'] for r in dev]);truth=[r['intent'] for r in dev]
result={'purpose':'exposed-data grouped development pilot; no final model-selection claim',
 'partition_csv_sha256':manifest['csv_sha256'],'python':platform.python_version(),'sklearn':importlib.metadata.version('scikit-learn'),
 'train_n':len(train),'validation_n':len(dev),'fit_seconds':seconds,
 'macro_f1':f1_score(truth,pred,labels=labels,average='macro',zero_division=0),
 'per_category':classification_report(truth,pred,labels=labels,output_dict=True,zero_division=0),
 'confusion_matrix':confusion_matrix(truth,pred,labels=labels).tolist(),'label_order':labels,
 'predictions':[{'id':r['id'],'group':r['semantic_group'],'expected':r['intent'],'predicted':str(v)} for r,v in zip(dev,pred)],
 'control_diagnostics':[{'id':r['id'],'question':r['question'],'predicted':str(model.predict([r['question']])[0]),'expected_handling':'application clarification or boundary control; no single-label ground truth'} for r in rows if r['split']=='control'],
 'limitations':['One or very few questions per validation category.','Pilot score not independent final evaluation.','No rejection threshold or classifier selection determined.','No answer, citation, patient-context, GPU or laptop co-load validation.']}
target=p/'baseline_pilot_result.json'
assert not target.exists(),'Refusing to overwrite a result'
target.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({'macro_f1':result['macro_f1'],'train':len(train),'validation':len(dev),'result':str(target)},indent=2))
