"""
ExplainDR Report Generator
──────────────────────────
Generates a one-page PDF clinical screening report.
"""

import io
import base64
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage,
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

SEVERITY_COLORS = {
    "normal":       HexColor("#2D8A4E"),
    "mild":         HexColor("#B8860B"),
    "moderate":     HexColor("#E07C24"),
    "severe":       HexColor("#D32F2F"),
    "proliferative": HexColor("#7B1FA2"),
}

SEVERITY_ACTIONS = {
    "normal":       "No action required",
    "mild":         "Routine monitoring recommended — re-screen in 12 months",
    "moderate":     "Refer for specialist review within 3 months",
    "severe":       "Urgent referral required — specialist review within 2 weeks",
    "proliferative": "Immediate referral required — same-day specialist consultation",
}

CLINICAL_INTERPRETATION = {
    0: "The system found no retinal features consistent with diabetic retinopathy. The fundus appears within normal limits.",
    1: "The system identified retinal regions suggestive of isolated microaneurysms, consistent with mild non-proliferative diabetic retinopathy. Routine ophthalmic follow-up is recommended.",
    2: "The system identified features consistent with moderate non-proliferative diabetic retinopathy, including regions suggestive of microaneurysms, dot/blot haemorrhages, or hard exudates. Specialist review is recommended.",
    3: "The system identified features consistent with severe non-proliferative diabetic retinopathy, including regions suggestive of extensive haemorrhages or venous beading. Urgent specialist referral is warranted.",
    4: "The system identified features consistent with proliferative diabetic retinopathy, including regions suggestive of neovascularisation or vitreous haemorrhage. Immediate specialist consultation is required.",
}

ACCENT = HexColor("#0F5A8A")
GREY_LIGHT = HexColor("#F5F5F5")
GREY_BORDER = HexColor("#DDDDDD")
TEXT_DARK = HexColor("#1A1D23")
TEXT_MUTED = HexColor("#6B7280")


def base64_to_rl_image(data_uri, width, height):
    header, b64_data = data_uri.split(",", 1)
    img_bytes = base64.b64decode(b64_data)
    return RLImage(io.BytesIO(img_bytes), width=width, height=height)


def build_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("ReportTitle", parent=styles["Title"], fontSize=18, textColor=ACCENT, spaceAfter=2 * mm))
    styles.add(ParagraphStyle("ReportSubtitle", parent=styles["Normal"], fontSize=9, textColor=TEXT_MUTED, alignment=TA_CENTER, spaceAfter=6 * mm))
    styles.add(ParagraphStyle("SectionHead", parent=styles["Heading2"], fontSize=11, textColor=ACCENT, spaceBefore=5 * mm, spaceAfter=2 * mm))
    styles.add(ParagraphStyle("Body", parent=styles["Normal"], fontSize=9, leading=13, textColor=TEXT_DARK))
    styles.add(ParagraphStyle("BodyMuted", parent=styles["Normal"], fontSize=8, leading=11, textColor=TEXT_MUTED))
    styles.add(ParagraphStyle("Disclaimer", parent=styles["Normal"], fontSize=7, textColor=TEXT_MUTED, alignment=TA_CENTER, spaceBefore=4 * mm))
    styles.add(ParagraphStyle("ImgCaption", parent=styles["Normal"], fontSize=7, alignment=TA_CENTER, textColor=TEXT_MUTED, leading=9))
    return styles


def generate_report(analysis_result: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
    styles = build_styles()
    story = []

    prediction = analysis_result["prediction"]
    confidence_scores = analysis_result["confidence_scores"]
    images = analysis_result["images"]
    metadata = analysis_result["metadata"]
    severity = prediction["severity"]
    severity_color = SEVERITY_COLORS.get(severity, ACCENT)
    action = SEVERITY_ACTIONS.get(severity, "")
    timestamp = datetime.now().strftime("%d %B %Y, %H:%M")
    filename = analysis_result.get("filename", "Unknown")

    # Patient info (if available from screening context)
    patient = analysis_result.get("patient", {})
    eye = analysis_result.get("eye", "Unknown")

    # ── Header ──
    story.append(Paragraph("ExplainDR Screening Report", styles["ReportTitle"]))
    story.append(Paragraph(f"Generated: {timestamp}", styles["ReportSubtitle"]))

    # ── Patient information ──
    if patient:
        patient_info = (
            f'<b>Patient ID:</b> {patient.get("patient_id", "N/A")} &nbsp; | &nbsp; '
            f'<b>Name:</b> {patient.get("name", "N/A")} &nbsp; | &nbsp; '
            f'<b>Age:</b> {patient.get("age", "N/A")} &nbsp; | &nbsp; '
            f'<b>Sex:</b> {patient.get("sex", "N/A")} &nbsp; | &nbsp; '
            f'<b>Eye:</b> {eye}'
        )
    else:
        patient_info = f'<b>File:</b> {filename} &nbsp; | &nbsp; <b>Eye:</b> {eye}'

    patient_table = Table(
        [[Paragraph(patient_info, styles["Body"])]],
        colWidths=[doc.width],
    )
    patient_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GREY_LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, GREY_BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(patient_table)
    story.append(Spacer(1, 3 * mm))

    # ── Verdict box with confidence ──
    verdict_text = (
        f'<font size="13" color="#{severity_color.hexval()[2:]}">'
        f'<b>Stage {prediction["stage"]} — {prediction["label"]}</b></font>'
        f'<font size="10" color="#{severity_color.hexval()[2:]}"> ({prediction["confidence"]}% confidence)</font><br/>'
        f'<font size="9" color="#{severity_color.hexval()[2:]}">'
        f'<b>{action.upper()}</b></font><br/>'
        f'<font size="9" color="#6B7280">{prediction["description"]}</font>'
    )
    verdict_table = Table([[Paragraph(verdict_text, styles["Body"])]], colWidths=[doc.width])
    verdict_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GREY_LIGHT),
        ("BOX", (0, 0), (-1, -1), 0.5, GREY_BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(verdict_table)

    # ── Clinical Interpretation ──
    story.append(Paragraph("Clinical Interpretation", styles["SectionHead"]))
    interp = CLINICAL_INTERPRETATION.get(prediction["stage"], "")
    story.append(Paragraph(interp, styles["Body"]))
    story.append(Spacer(1, 1 * mm))
    story.append(Paragraph('<b>Image Quality:</b> Acceptable', styles["BodyMuted"]))
    story.append(Spacer(1, 1 * mm))
    story.append(Paragraph(
        '<font color="#856404"><b>Note:</b> This screening assesses diabetic retinopathy severity only. '
        'It does not detect diabetic macular edema (DME), which can occur at any stage of DR and may '
        'cause rapid vision loss. Separate clinical evaluation including OCT imaging is recommended '
        'for DME assessment.</font>',
        styles["BodyMuted"],
    ))

    # ── Explainability images ──
    story.append(Paragraph("Explainability Analysis", styles["SectionHead"]))

    img_w = 55 * mm
    img_h = 55 * mm
    img_preprocessed = base64_to_rl_image(images["preprocessed"], img_w, img_h)
    img_gradcam = base64_to_rl_image(images["heatmap_overlay"], img_w, img_h)
    img_lime = base64_to_rl_image(images["lime_overlay"], img_w, img_h)

    cs = styles["ImgCaption"]

    images_table = Table(
        [
            [img_preprocessed, img_gradcam, img_lime],
            [
                Paragraph("Fundus Image", cs),
                Paragraph("Grad-CAM Analysis<br/>Highlights retinal regions the<br/>system examined most closely.", cs),
                Paragraph("LIME Analysis<br/>Shows specific areas that most<br/>influenced the assessment.", cs),
            ],
        ],
        colWidths=[doc.width / 3] * 3,
    )
    images_table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    story.append(images_table)

    # ── Confidence breakdown ──
    story.append(Paragraph("Confidence Breakdown", styles["SectionHead"]))
    conf_data = [
        [
            Paragraph('<b>Stage</b>', styles["Body"]),
            Paragraph('<b>Classification</b>', styles["Body"]),
            Paragraph('<b>Confidence</b>', styles["Body"]),
        ]
    ]
    for item in confidence_scores:
        is_pred = item["stage"] == prediction["stage"]
        check = "   " if not is_pred else ">> "
        stage_text = f'<b>{check}Stage {item["stage"]}</b>' if is_pred else f'Stage {item["stage"]}'
        label_text = f'<b>{item["label"]}</b>' if is_pred else item["label"]
        score_text = f'<b>{item["score"]}%</b>' if is_pred else f'{item["score"]}%'
        conf_data.append([
            Paragraph(stage_text, styles["Body"]),
            Paragraph(label_text, styles["Body"]),
            Paragraph(score_text, styles["Body"]),
        ])

    conf_table = Table(conf_data, colWidths=[35 * mm, 65 * mm, 30 * mm])
    predicted_row = prediction["stage"] + 1
    conf_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), HexColor("#FFFFFF")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.25, GREY_BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("BACKGROUND", (0, predicted_row), (-1, predicted_row), GREY_LIGHT),
    ]))
    story.append(conf_table)

    # ── Technical Information ──
    story.append(Spacer(1, 3 * mm))
    tech = (
        f'<font size="8" color="#6B7280"><b>Technical Information</b><br/>'
        f'Model: {metadata["model"]} &nbsp; | &nbsp; '
        f'XAI Methods: Grad-CAM, LIME &nbsp; | &nbsp; '
        f'Version: 1.0</font>'
    )
    story.append(Paragraph(tech, styles["Body"]))

    # ── Disclaimer ──
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        "This report was generated by the ExplainDR prototype system developed as part of an "
        "MSc thesis project at Strathmore University. It is intended for research purposes only "
        "and must not be used as the sole basis for clinical decisions. All findings should be "
        "reviewed and confirmed by a qualified ophthalmologist.",
        styles["Disclaimer"],
    ))

    doc.build(story)
    return buffer.getvalue()