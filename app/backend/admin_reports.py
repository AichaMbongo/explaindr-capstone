"""
Admin & Clinical Report Generation
───────────────────────────────────
PDF reports for system activity, performance, and patient history.
"""

import io
import json
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

from database import get_connection


FOOTER_TEXT = (
    "ExplainDR Prototype — Administrative/Research Use Only. "
    "This report summarises system activity and AI-assisted screening results. "
    "It is not a substitute for clinical diagnosis."
)


def _base_styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle("ReportTitle", parent=ss["Title"], fontSize=16, spaceAfter=4))
    ss.add(ParagraphStyle("ReportSubtitle", parent=ss["Normal"], fontSize=10, textColor=colors.grey, alignment=TA_CENTER, spaceAfter=12))
    ss.add(ParagraphStyle("SectionHead", parent=ss["Heading2"], fontSize=12, spaceBefore=14, spaceAfter=6))
    ss.add(ParagraphStyle("Body", parent=ss["Normal"], fontSize=9, leading=13))
    ss.add(ParagraphStyle("FooterNote", parent=ss["Normal"], fontSize=7, textColor=colors.grey, alignment=TA_CENTER, spaceBefore=20))
    ss.add(ParagraphStyle("StatLabel", parent=ss["Normal"], fontSize=8, textColor=colors.grey))
    ss.add(ParagraphStyle("StatValue", parent=ss["Normal"], fontSize=14, leading=18))
    return ss


def _table_style():
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F5A8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ])


def generate_activity_report(date_from: str = None, date_to: str = None) -> bytes:
    """Generates a screening activity PDF report."""
    conn = get_connection()

    where = "WHERE 1=1"
    params = []
    if date_from:
        where += " AND date(s.created_at) >= ?"
        params.append(date_from)
    if date_to:
        where += " AND date(s.created_at) <= ?"
        params.append(date_to)

    total = conn.execute(f"SELECT COUNT(*) as n FROM screenings s {where}", params).fetchone()["n"]
    patients = conn.execute(f"SELECT COUNT(DISTINCT patient_id) as n FROM screenings s {where}", params).fetchone()["n"]
    urgent = conn.execute(f"SELECT COUNT(*) as n FROM screenings s {where} AND prediction_stage >= 3", params).fetchone()["n"]

    avg_conf = conn.execute(f"SELECT AVG(confidence) as avg FROM screenings s {where}", params).fetchone()["avg"]
    avg_conf = round(avg_conf, 1) if avg_conf else 0

    stage_dist = conn.execute(
        f"SELECT prediction_stage, prediction_label, COUNT(*) as count FROM screenings s {where} GROUP BY prediction_stage ORDER BY prediction_stage", params
    ).fetchall()

    actions = conn.execute(
        f"SELECT clinical_action, COUNT(*) as count FROM screenings s {where} AND clinical_action IS NOT NULL GROUP BY clinical_action", params
    ).fetchall()

    recent = conn.execute(
        f"""SELECT s.prediction_stage, s.prediction_label, s.confidence, s.eye, s.created_at,
            s.clinical_action, p.patient_id
        FROM screenings s JOIN patients p ON s.patient_id = p.id {where}
        ORDER BY s.created_at DESC LIMIT 20""", params
    ).fetchall()

    conn.close()

    date_range = ""
    if date_from and date_to:
        date_range = f"{date_from} to {date_to}"
    elif date_from:
        date_range = f"From {date_from}"
    elif date_to:
        date_range = f"Up to {date_to}"
    else:
        date_range = "All time"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm, leftMargin=15 * mm, rightMargin=15 * mm)
    styles = _base_styles()
    story = []

    story.append(Paragraph("ExplainDR — Screening Activity Report", styles["ReportTitle"]))
    story.append(Paragraph(f"Period: {date_range} | Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}", styles["ReportSubtitle"]))

    story.append(Paragraph("Summary", styles["SectionHead"]))
    summary_data = [
        ["Total Screenings", "Patients Screened", "Urgent / Specialist Referrals", "Avg Prediction Score"],
        [str(total), str(patients), str(urgent), f"{avg_conf}%"],
    ]
    t = Table(summary_data, colWidths=[130, 130, 160, 130])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
        ("FONTSIZE", (0, 1), (-1, 1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph(
        '<font color="#6B7280"><i>Prediction score represents model confidence and should not be interpreted as '
        'diagnostic accuracy. Screening data reflects prototype testing activity, not population-level prevalence.</i></font>',
        styles["Body"],
    ))
    story.append(Spacer(1, 6 * mm))

    if stage_dist:
        story.append(Paragraph("Stage Distribution", styles["SectionHead"]))
        sd = [["Stage", "Classification", "Count", "Percentage"]]
        for r in stage_dist:
            pct = round((r["count"] / total) * 100, 1) if total > 0 else 0
            sd.append([f"Stage {r['prediction_stage']}", r["prediction_label"], str(r["count"]), f"{pct}%"])
        t = Table(sd, colWidths=[60, 180, 60, 70])
        t.setStyle(_table_style())
        story.append(t)
        story.append(Spacer(1, 6 * mm))

    # Referral outcomes / recommendations
    story.append(Paragraph("Referral Outcomes", styles["SectionHead"]))
    referral_data = [["Recommended Action", "Count", "Percentage"]]
    action_labels = [
        ("No action required", 0, [0]),
        ("Routine monitoring", 0, [1]),
        ("Specialist referral", 0, [2]),
        ("Urgent / immediate referral", 0, [3, 4]),
    ]
    for label, _, stage_list in action_labels:
        count_val = sum(r["count"] for r in stage_dist if r["prediction_stage"] in stage_list)
        pct = round((count_val / total) * 100, 1) if total > 0 else 0
        referral_data.append([label, str(count_val), f"{pct}%"])
    pending_decisions = total - sum(r["count"] for r in actions) if actions else total
    if pending_decisions > 0:
        pct = round((pending_decisions / total) * 100, 1) if total > 0 else 0
        referral_data.append(["Pending clinical decision", str(pending_decisions), f"{pct}%"])
    t = Table(referral_data, colWidths=[200, 60, 70])
    t.setStyle(_table_style())
    story.append(t)
    story.append(Spacer(1, 6 * mm))

    if actions:
        story.append(Paragraph("Clinical Decisions", styles["SectionHead"]))
        labels = {"accepted": "Accepted", "refer_anyway": "Refer Anyway", "needs_review": "Needs Specialist Review"}
        ad = [["Decision", "Count", "Percentage"]]
        total_actioned = sum(r["count"] for r in actions)
        for r in actions:
            pct = round((r["count"] / total_actioned) * 100, 1) if total_actioned > 0 else 0
            ad.append([labels.get(r["clinical_action"], r["clinical_action"]), str(r["count"]), f"{pct}%"])
        pending = total - total_actioned
        if pending > 0:
            pct = round((pending / total) * 100, 1) if total > 0 else 0
            ad.append(["Pending Clinical Decision", str(pending), f"{pct}%"])
        t = Table(ad, colWidths=[200, 60, 70])
        t.setStyle(_table_style())
        story.append(t)
        story.append(Spacer(1, 6 * mm))

    if recent:
        story.append(Paragraph("Recent Screenings", styles["SectionHead"]))
        rd = [["Date", "Patient", "Eye", "Result", "Score", "Decision"]]
        eye_map = {"OD": "Right", "OS": "Left"}
        action_map = {"accepted": "Accepted", "refer_anyway": "Refer Anyway", "needs_review": "Needs Specialist Review"}
        for r in recent:
            rd.append([
                r["created_at"][:10] if r["created_at"] else "",
                r["patient_id"],
                eye_map.get(r["eye"], "—"),
                f"Stage {r['prediction_stage']} — {r['prediction_label']}",
                f"{r['confidence']}%",
                action_map.get(r["clinical_action"], "Pending Clinical Decision"),
            ])
        t = Table(rd, colWidths=[65, 55, 35, 135, 40, 95])
        t.setStyle(_table_style())
        story.append(t)

    story.append(Paragraph(FOOTER_TEXT, styles["FooterNote"]))
    doc.build(story)
    return buf.getvalue()


def generate_performance_report(date_from: str = None, date_to: str = None) -> bytes:
    """Generates a system performance PDF report."""
    conn = get_connection()

    where = "WHERE 1=1"
    params = []
    if date_from:
        where += " AND date(created_at) >= ?"
        params.append(date_from)
    if date_to:
        where += " AND date(created_at) <= ?"
        params.append(date_to)

    time_stats = conn.execute(
        f"SELECT MIN(processing_time) as mn, MAX(processing_time) as mx, AVG(processing_time) as avg, COUNT(*) as n FROM screenings {where} AND processing_time > 0", params
    ).fetchone()

    conf_stats = conn.execute(
        f"SELECT MIN(confidence) as mn, MAX(confidence) as mx, AVG(confidence) as avg, COUNT(CASE WHEN confidence < 60 THEN 1 END) as low FROM screenings {where}", params
    ).fetchone()

    breakdown_rows = conn.execute(
        f"SELECT timing_breakdown FROM screenings {where} AND timing_breakdown IS NOT NULL AND timing_breakdown != '{{}}'", params
    ).fetchall()

    timing_avg = {"preprocess": 0, "inference": 0, "gradcam": 0, "lime": 0, "total": 0}
    if breakdown_rows:
        counts = 0
        for row in breakdown_rows:
            try:
                t = json.loads(row["timing_breakdown"])
                for k in timing_avg:
                    timing_avg[k] += t.get(k, 0)
                counts += 1
            except (json.JSONDecodeError, TypeError):
                continue
        if counts > 0:
            timing_avg = {k: round(v / counts, 2) for k, v in timing_avg.items()}

    conn.close()

    date_range = ""
    if date_from and date_to:
        date_range = f"{date_from} to {date_to}"
    elif date_from:
        date_range = f"From {date_from}"
    else:
        date_range = "All time"

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm, leftMargin=15 * mm, rightMargin=15 * mm)
    styles = _base_styles()
    story = []

    story.append(Paragraph("ExplainDR — System Performance Report", styles["ReportTitle"]))
    story.append(Paragraph(f"Period: {date_range} | Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}", styles["ReportSubtitle"]))

    story.append(Paragraph("Processing Performance", styles["SectionHead"]))
    story.append(Paragraph(f"Evaluated across {time_stats['n'] or 0} screenings with timing data.", styles["Body"]))
    story.append(Spacer(1, 3 * mm))

    td = [["Component", "Average Time"]]
    td.append(["Preprocessing (CLAHE)", f"{timing_avg['preprocess']}s"])
    td.append(["EfficientNet-B0 inference", f"{timing_avg['inference']}s"])
    td.append(["Grad-CAM generation", f"{timing_avg['gradcam']}s"])
    td.append(["LIME generation", f"{timing_avg['lime']}s"])
    td.append(["Total analysis time", f"{timing_avg['total']}s"])
    t = Table(td, colWidths=[200, 100])
    t.setStyle(_table_style())
    story.append(t)
    story.append(Spacer(1, 4 * mm))

    perf_data = [
        ["Fastest", "Average", "Slowest", "Screenings Timed"],
        [
            f"{round(time_stats['mn'], 1)}s" if time_stats["mn"] else "—",
            f"{round(time_stats['avg'], 1)}s" if time_stats["avg"] else "—",
            f"{round(time_stats['mx'], 1)}s" if time_stats["mx"] else "—",
            str(time_stats["n"] or 0),
        ],
    ]
    t = Table(perf_data, colWidths=[100, 100, 100, 100])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
        ("FONTSIZE", (0, 1), (-1, 1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("Model Behaviour", styles["SectionHead"]))
    mb = [
        ["Avg Prediction Score", "Min Score", "Max Score", "Low Score (<60%)"],
        [
            f"{round(conf_stats['avg'], 1)}%" if conf_stats["avg"] else "—",
            f"{round(conf_stats['mn'], 1)}%" if conf_stats["mn"] else "—",
            f"{round(conf_stats['mx'], 1)}%" if conf_stats["mx"] else "—",
            str(conf_stats["low"] or 0),
        ],
    ]
    t = Table(mb, colWidths=[120, 100, 100, 120])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
        ("FONTSIZE", (0, 1), (-1, 1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("Deployment Characteristics", styles["SectionHead"]))
    dep = [["Characteristic", "Value"]]
    dep.append(["Inference mode", "CPU-only (no GPU required)"])
    dep.append(["Internet required for screening", "No"])
    dep.append(["Deployment type", "Local workstation"])
    dep.append(["Model architecture", "EfficientNet-B0"])
    dep.append(["XAI methods", "Grad-CAM, LIME"])
    t = Table(dep, colWidths=[200, 200])
    t.setStyle(_table_style())
    story.append(t)

    story.append(Paragraph(FOOTER_TEXT, styles["FooterNote"]))
    doc.build(story)
    return buf.getvalue()


def generate_patient_history_report(patient_db_id: int) -> bytes:
    """Generates a patient screening history PDF report."""
    conn = get_connection()

    patient = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_db_id,)).fetchone()
    if not patient:
        conn.close()
        raise ValueError("Patient not found.")

    screenings = conn.execute(
        """SELECT prediction_stage, prediction_label, severity, confidence, eye,
                  clinical_action, created_at
           FROM screenings WHERE patient_id = ? ORDER BY created_at ASC""",
        (patient_db_id,),
    ).fetchall()

    conn.close()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15 * mm, bottomMargin=15 * mm, leftMargin=15 * mm, rightMargin=15 * mm)
    styles = _base_styles()
    story = []

    story.append(Paragraph("ExplainDR — Patient Screening History", styles["ReportTitle"]))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}", styles["ReportSubtitle"]))

    story.append(Paragraph("Patient Summary", styles["SectionHead"]))
    info = [["Patient ID", "Name", "Age", "Sex"]]
    info.append([
        patient["patient_id"],
        patient["name"],
        f"{patient['age']} years" if patient["age"] else "—",
        patient["sex"] or "—",
    ])
    t = Table(info, colWidths=[80, 180, 80, 80])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F5A8A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t)
    story.append(Spacer(1, 4 * mm))

    summary_data = [["Total Screenings", "Latest Assessment", "Latest Recommendation"]]
    if screenings:
        latest = screenings[-1]
        action_map = {"accepted": "Accepted", "refer_anyway": "Referred", "needs_review": "Needs Review"}
        summary_data.append([
            str(len(screenings)),
            f"Stage {latest['prediction_stage']} — {latest['prediction_label']}",
            action_map.get(latest["clinical_action"], "Pending"),
        ])
    else:
        summary_data.append(["0", "—", "—"])
    t = Table(summary_data, colWidths=[120, 180, 140])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D1D5DB")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F3F4F6")),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t)
    story.append(Spacer(1, 6 * mm))

    if len(screenings) > 1:
        story.append(Paragraph("Assessment Trajectory", styles["SectionHead"]))
        eye_map = {"OD": "Right eye", "OS": "Left eye"}

        for eye_code, eye_name in [("OD", "Right eye"), ("OS", "Left eye")]:
            eye_screenings = [s for s in screenings if s["eye"] == eye_code]
            if len(eye_screenings) >= 1:
                stages = [f"Stage {s['prediction_stage']} ({s['prediction_label']})" for s in eye_screenings]
                if len(eye_screenings) == 1:
                    story.append(Paragraph(
                        f"<b>{eye_name}:</b> {stages[0]} — single screening recorded.",
                        styles["Body"],
                    ))
                else:
                    trajectory = " → ".join(stages)
                    story.append(Paragraph(
                        f"<b>{eye_name}:</b> AI-assessed DR severity across {len(eye_screenings)} screenings: {trajectory}",
                        styles["Body"],
                    ))
                story.append(Spacer(1, 2 * mm))

        unknown_screenings = [s for s in screenings if s["eye"] not in ("OD", "OS")]
        if unknown_screenings:
            stages = [f"Stage {s['prediction_stage']} ({s['prediction_label']})" for s in unknown_screenings]
            story.append(Paragraph(
                f"<b>Eye unspecified:</b> {' → '.join(stages)}",
                styles["Body"],
            ))
            story.append(Spacer(1, 2 * mm))

        story.append(Spacer(1, 2 * mm))

    if screenings:
        story.append(Paragraph("Screening History", styles["SectionHead"]))
        eye_map = {"OD": "Right", "OS": "Left"}
        action_map = {"accepted": "Accepted", "refer_anyway": "Referred", "needs_review": "Review"}
        hd = [["Date", "Eye", "AI Assessment", "Score", "Decision"]]
        for s in screenings:
            hd.append([
                s["created_at"][:10] if s["created_at"] else "",
                eye_map.get(s["eye"], "—"),
                f"Stage {s['prediction_stage']} — {s['prediction_label']}",
                f"{s['confidence']}%",
                action_map.get(s["clinical_action"], "Pending"),
            ])
        t = Table(hd, colWidths=[70, 45, 180, 50, 70])
        t.setStyle(_table_style())
        story.append(t)

    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph(
        "ExplainDR Prototype — This report summarises AI-assisted screening results for this patient. "
        "AI assessments are not clinical diagnoses. Final diagnostic and treatment decisions remain with "
        "the attending clinician. This system does not detect diabetic macular edema (DME).",
        styles["FooterNote"],
    ))

    doc.build(story)
    return buf.getvalue()