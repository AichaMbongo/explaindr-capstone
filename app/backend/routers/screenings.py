"""Screening routes — analyse, save, and manage screenings."""

from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel
from PIL import Image
import io

from inference import explaindr_model
from database import (
    get_patient, save_screening, get_patient_screenings,
    get_screening, update_clinical_action,
)

router = APIRouter(prefix="/api", tags=["screenings"])


class ClinicalAction(BaseModel):
    action: str


async def _validate_and_open(file: UploadFile):
    """Shared image validation."""
    allowed = ["image/jpeg", "image/png"]
    if file.content_type not in allowed:
        raise HTTPException(400, f"Unsupported file type: {file.content_type}. Upload JPEG or PNG.")

    contents = await file.read()
    try:
        img = Image.open(io.BytesIO(contents))
        img.verify()
    except Exception:
        raise HTTPException(400, "The file could not be read as a valid image.")

    if not explaindr_model._loaded:
        raise HTTPException(503, "Model not loaded. Ensure weighted_best_model.pth is in backend/models/.")

    return Image.open(io.BytesIO(contents))


@router.post("/analyse")
async def analyse_image(file: UploadFile = File(...)):
    """Analyse an image without saving to a patient record."""
    image = await _validate_and_open(file)
    try:
        result = explaindr_model.predict(image)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, f"Inference failed: {e}")
    return {"filename": file.filename, **result}


@router.post("/patients/{patient_db_id}/screenings")
async def create_screening(
    patient_db_id: int,
    file: UploadFile = File(...),
    eye: str = Form("Unknown"),
):
    """Analyse and save screening to patient record."""
    patient = get_patient(patient_db_id)
    if not patient:
        raise HTTPException(404, "Patient not found.")
    if eye not in ("OD", "OS", "Unknown"):
        raise HTTPException(400, "Eye must be OD (right), OS (left), or Unknown.")

    image = await _validate_and_open(file)

    try:
        result = explaindr_model.predict(image)
        result["filename"] = file.filename
    except ValueError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        raise HTTPException(500, f"Inference failed: {e}")

    screening = save_screening(patient_db_id, result, eye)

    return {
        "screening_id": screening["id"],
        "patient": patient,
        "filename": file.filename,
        **result,
    }


@router.get("/patients/{patient_db_id}/screenings")
def list_patient_screenings(patient_db_id: int):
    patient = get_patient(patient_db_id)
    if not patient:
        raise HTTPException(404, "Patient not found.")
    return get_patient_screenings(patient_db_id)


@router.get("/screenings/{screening_id}")
def get_screening_detail(screening_id: int):
    screening = get_screening(screening_id)
    if not screening:
        raise HTTPException(404, "Screening not found.")
    return screening


@router.put("/screenings/{screening_id}/action")
def set_clinical_action(screening_id: int, body: ClinicalAction):
    try:
        updated = update_clinical_action(screening_id, body.action)
    except ValueError as e:
        raise HTTPException(400, str(e))
    if not updated:
        raise HTTPException(404, "Screening not found.")
    return {"status": "ok", "screening_id": screening_id, "action": body.action}