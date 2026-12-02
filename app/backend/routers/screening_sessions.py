"""Authenticated single-service sessions and immutable assessment history."""
from io import BytesIO
from typing import Literal
import warnings
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, Query
from pydantic import BaseModel, ConfigDict, Field
from PIL import Image, UnidentifiedImageError
from fastapi.responses import Response
from access_control import clinician
from assessment_engine import engine
from dashboard_summary import clinician_dashboard
import session_store as store

router=APIRouter(prefix='/api',tags=['screening sessions'],dependencies=[Depends(clinician)])


@router.get('/clinician/dashboard')
def summary(user=Depends(clinician)):
    return clinician_dashboard(user['id'])


class Revision(BaseModel):
    model_config=ConfigDict(extra='forbid')
    expected_revision: int=Field(ge=0)


class ClinicalAction(Revision):
    expected_revision: int=Field(ge=1)
    eye: Literal['OD','OS']
    clinical_assessment: str=Field(min_length=1,max_length=2000)
    notes: str=Field(default='',max_length=5000)
    next_steps: str=Field(default='',max_length=5000)


@router.post('/patients/{patient_id}/screening-sessions',status_code=201)
def start(patient_id:int,user=Depends(clinician)):
    return store.start_session(patient_id,user['id'])


@router.get('/patients/{patient_id}/screening-sessions')
def history(patient_id:int):
    return store.list_sessions(patient_id)


@router.get('/screening-sessions/{session_id}')
def detail(session_id:int):
    return store.detail(session_id)


@router.post('/screening-sessions/{session_id}/close')
def close(session_id:int,user=Depends(clinician)):
    return store.close_session(session_id,user['id'])


@router.post('/screening-sessions/{session_id}/images',status_code=201)
async def upload(session_id:int,eye:Literal['OD','OS']=Form(...),file:UploadFile=File(...),user=Depends(clinician)):
    if file.content_type not in ('image/png','image/jpeg'):
        raise HTTPException(415,'Use a JPEG or PNG retinal image.')
    contents=await file.read(10*1024*1024+1)
    if len(contents)>10*1024*1024:
        raise HTTPException(413,'The image must be no larger than 10 MiB.')
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error',Image.DecompressionBombWarning)
            with Image.open(BytesIO(contents)) as image:
                if image.format not in ('JPEG','PNG') or image.width*image.height>25_000_000:
                    raise ValueError('Image format or dimensions not supported.')
                actual_type='image/png' if image.format=='PNG' else 'image/jpeg'
                image.verify()
    except (UnidentifiedImageError,OSError,ValueError,Image.DecompressionBombError,Image.DecompressionBombWarning):
        raise HTTPException(422,'The image could not be decoded or exceeds the supported dimensions.')
    return store.add_image(session_id,user['id'],eye,contents,actual_type)


@router.get('/screening-sessions/{session_id}/images/{image_id}')
def original_image(session_id:int,image_id:int):
    contents,media_type=store.image_content(session_id,image_id)
    return Response(contents,media_type=media_type,headers={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff'})


@router.post('/screening-sessions/{session_id}/images/{image_id}/assessments',status_code=201)
def assess(session_id:int,image_id:int,body:Revision,user=Depends(clinician),runner=Depends(engine)):
    image=store.image_for_assessment(session_id,image_id)
    # Reject stale revisions before expensive work; the transaction checks again afterwards.
    current=[a['revision_number'] for a in store.detail(session_id)['assessments'] if a['image_id']==image_id]
    if max(current,default=0)!=body.expected_revision:
        raise HTTPException(409,'Assessment revision changed. Refresh before trying again.')
    predict,provenance=runner
    try:
        result=predict(image['image_bytes'])
    except Exception:
        return store.save_assessment(session_id,image_id,user['id'],body.expected_revision,None,provenance,failure='analysis_failed')
    return store.save_assessment(session_id,image_id,user['id'],body.expected_revision,result,provenance)


@router.post('/screening-sessions/{session_id}/assessments/{assessment_id}/clinical-actions',status_code=201)
def action(session_id:int,assessment_id:int,body:ClinicalAction,user=Depends(clinician)):
    if not body.clinical_assessment.strip():
        raise HTTPException(422,'Enter your clinical assessment.')
    return store.add_action(session_id,assessment_id,user['id'],body.expected_revision,body.eye,body.clinical_assessment,body.notes,body.next_steps)


@router.get('/screening-sessions/{session_id}/assessments/{assessment_id}')
def result(session_id:int,assessment_id:int,eye:Literal['OD','OS'],expected_revision:int=Query(ge=1)):
    return store.assessment_result(session_id,assessment_id,eye,expected_revision)
