"""Adapter to the existing historical model; output is a suggestion, not diagnosis."""
from io import BytesIO
import hashlib
import json
from pathlib import Path
from threading import Lock
from PIL import Image
from fastapi import HTTPException

_MODEL_LOCK = Lock()


def engine():
    from inference import explaindr_model, STAGE_LABELS
    if not explaindr_model._loaded or not getattr(explaindr_model,'checkpoint_sha256',None):
        raise HTTPException(503,'A model with recorded checkpoint provenance must be loaded first.')
    code_hash=hashlib.sha256((Path(__file__).parent/'inference.py').read_bytes()).hexdigest()
    bias=[float(v) for v in explaindr_model.bias_vector.cpu().tolist()]
    manifest={'checkpoint':explaindr_model.checkpoint_sha256,'code':code_hash,'bias':bias,
              'labels':{key: value['name'] for key,value in STAGE_LABELS.items()}}
    fingerprint=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    provenance={'version_label':'historical-'+fingerprint,'model_name':'EfficientNet-B0',
                'checkpoint_hash':manifest['checkpoint'],'preprocessing_version':code_hash,
                'label_mapping_version':json.dumps(manifest['labels'],sort_keys=True)}

    def predict(contents):
        with _MODEL_LOCK, Image.open(BytesIO(contents)) as image:
            result=explaindr_model.predict(image.convert('RGB'))
        # Keep probabilities/provenance but do not promote grade-derived lesion or care text.
        result['prediction']['description']='Suggested grade for clinician review. This does not confirm particular lesions or determine care.'
        result['explanations']={method:{'method':label,'description':'Highlighted areas influenced the model output; they do not independently confirm lesions.'}
                                for method,label in (('gradcam','Grad-CAM'),('lime','LIME'))}
        return result
    return predict,provenance
