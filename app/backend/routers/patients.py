"""Patient management routes."""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from database import (
    create_patient, get_patient, search_patients, update_patient,
    get_patient_screenings, generate_patient_id,
)

router = APIRouter(prefix="/api/patients", tags=["patients"])


class PatientCreate(BaseModel):
    patient_id: str
    name: str
    age: Optional[int] = None
    sex: Optional[str] = None

class PatientUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
    sex: Optional[str] = None


@router.get("/next-id")
def next_patient_id():
    return {"patient_id": generate_patient_id()}


@router.post("")
def register_patient(patient: PatientCreate):
    if patient.sex and patient.sex not in ("Male", "Female", "Other"):
        raise HTTPException(400, "Sex must be Male, Female, or Other.")
    try:
        return create_patient(patient.patient_id, patient.name, patient.age, patient.sex)
    except ValueError as e:
        raise HTTPException(409, str(e))


@router.get("")
def list_patients(q: str = Query("", description="Search by patient ID or name")):
    return search_patients(q)


@router.get("/{patient_db_id}")
def get_patient_detail(patient_db_id: int):
    patient = get_patient(patient_db_id)
    if not patient:
        raise HTTPException(404, "Patient not found.")
    screenings = get_patient_screenings(patient_db_id)
    return {
        **patient,
        "screenings": [
            {
                "id": s["id"],
                "eye": s["eye"],
                "prediction_stage": s["prediction_stage"],
                "prediction_label": s["prediction_label"],
                "confidence": s["confidence"],
                "severity": s["severity"],
                "created_at": s["created_at"],
            }
            for s in screenings
        ],
    }


@router.put("/{patient_db_id}")
def update_patient_detail(patient_db_id: int, update: PatientUpdate):
    updated = update_patient(patient_db_id, update.name, update.age, update.sex)
    if not updated:
        raise HTTPException(404, "Patient not found.")
    return updated