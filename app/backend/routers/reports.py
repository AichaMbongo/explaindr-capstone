"""Report generation routes."""

from fastapi import APIRouter, HTTPException, Query, Depends
from access_control import clinician, administrator
from fastapi.responses import Response
from typing import Optional
from database import get_screening, get_patient
from report import generate_report

router = APIRouter(prefix="/api", tags=["reports"])


@router.post("/report/generate", dependencies=[Depends(clinician)])
async def generate_report_from_result(request: dict):
    """Generate PDF from cached analysis result (no re-inference)."""
    try:
        pdf_bytes = generate_report(request)
    except Exception as e:
        raise HTTPException(500, f"Report generation failed: {e}")

    filename = request.get("filename", "screening")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=ExplainDR_Report_{filename}.pdf"},
    )


@router.get("/screenings/{screening_id}/report", dependencies=[Depends(clinician)])
def get_screening_report(screening_id: int):
    """Regenerate PDF from stored screening data."""
    screening = get_screening(screening_id)
    if not screening:
        raise HTTPException(404, "Screening not found.")

    patient = get_patient(screening["patient_id"])
    report_data = {
        "filename": screening.get("filename", ""),
        "prediction": {
            "stage": screening["prediction_stage"],
            "label": screening["prediction_label"],
            "severity": screening["severity"],
            "description": screening.get("description", ""),
            "confidence": screening["confidence"],
        },
        "confidence_scores": screening.get("confidence_scores", []),
        "images": {
            "preprocessed": screening.get("images_preprocessed", ""),
            "heatmap_overlay": screening.get("images_gradcam", ""),
            "lime_overlay": screening.get("images_lime", ""),
        },
        "metadata": {
            "model": screening.get("model", "EfficientNet-B0"),
            "bias_vector": screening.get("bias_vector", []),
            "device": screening.get("device", "cpu"),
        },
        "patient": patient,
        "eye": screening.get("eye", "Unknown"),
    }

    try:
        pdf_bytes = generate_report(report_data)
    except Exception as e:
        raise HTTPException(500, f"Report generation failed: {e}")

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=ExplainDR_Report_{screening_id}.pdf"},
    )


@router.get("/reports/activity", dependencies=[Depends(administrator)])
def activity_report(date_from: Optional[str] = None, date_to: Optional[str] = None):
    """Generate screening activity PDF report."""
    from admin_reports import generate_activity_report
    try:
        pdf_bytes = generate_activity_report(date_from, date_to)
    except Exception as e:
        raise HTTPException(500, f"Report generation failed: {e}")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=ExplainDR_Activity_Report.pdf"},
    )


@router.get("/reports/performance", dependencies=[Depends(administrator)])
def performance_report(date_from: Optional[str] = None, date_to: Optional[str] = None):
    """Generate system performance PDF report."""
    from admin_reports import generate_performance_report
    try:
        pdf_bytes = generate_performance_report(date_from, date_to)
    except Exception as e:
        raise HTTPException(500, f"Report generation failed: {e}")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=ExplainDR_Performance_Report.pdf"},
    )


@router.get("/reports/patient/{patient_db_id}/history", dependencies=[Depends(clinician)])
def patient_history_report(patient_db_id: int):
    """Generate patient screening history PDF report."""
    from admin_reports import generate_patient_history_report
    try:
        pdf_bytes = generate_patient_history_report(patient_db_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
    except Exception as e:
        raise HTTPException(500, f"Report generation failed: {e}")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=ExplainDR_Patient_History_{patient_db_id}.pdf"},
    )
