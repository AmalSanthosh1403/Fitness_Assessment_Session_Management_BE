from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _val(value, suffix: str = "") -> str:
    if value is None or value == "":
        return "N/A"
    return f"{value}{suffix}"


def build_assessment_pdf_bytes(assessment, telemetry_summary: dict | None = None) -> bytes:
    """Render a structured fitness assessment report PDF using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
    )
    styles = getSampleStyleSheet()
    elements = []

    # Title Header
    elements.append(Paragraph("Fitness Assessment Report", styles["Title"]))
    elements.append(Spacer(1, 6 * mm))

    client_name = assessment.client.user.get_full_name() or assessment.client.user.username
    trainer_name = assessment.trainer.user.get_full_name() or assessment.trainer.user.username

    meta_rows = [
        ["Assessment ID", str(assessment.id)],
        ["Assessed At (UTC)", assessment.assessed_at.strftime("%Y-%m-%d %H:%M")],
        ["Client", f"{client_name} ({assessment.client.user.email})"],
        ["Trainer", f"{trainer_name} ({assessment.trainer.specialization or 'General Fitness'})"],
    ]
    meta_table = Table(meta_rows, colWidths=[48 * mm, 122 * mm])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F7")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#1F2937")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(meta_table)
    elements.append(Spacer(1, 7 * mm))

    # Core Fitness Metrics
    elements.append(Paragraph("Body Composition & Vital Metrics", styles["Heading3"]))
    elements.append(Spacer(1, 2 * mm))

    bp_str = "N/A"
    if assessment.blood_pressure_systolic and assessment.blood_pressure_diastolic:
        bp_str = f"{assessment.blood_pressure_systolic}/{assessment.blood_pressure_diastolic} mmHg"

    metrics_rows = [
        ["Metric", "Measured Value"],
        ["Weight", _val(assessment.weight_kg, " kg")],
        ["Height", _val(assessment.height_cm, " cm")],
        ["BMI", f"{assessment.bmi} ({assessment.bmi_category})"],
        ["Body Fat Percentage", _val(assessment.body_fat_percentage, " %")],
        ["Muscle Mass", _val(assessment.muscle_mass_kg, " kg")],
        ["Resting Heart Rate", _val(assessment.resting_heart_rate, " bpm")],
        ["Blood Pressure", bp_str],
        ["VO2 Max", _val(assessment.vo2_max, " mL/kg/min")],
    ]
    metrics_table = Table(metrics_rows, colWidths=[70 * mm, 100 * mm])
    metrics_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(metrics_table)
    elements.append(Spacer(1, 7 * mm))

    # Optional Session Telemetry Summary
    if telemetry_summary and telemetry_summary.get("reading_count", 0) > 0:
        elements.append(Paragraph("Linked Session Device Telemetry Summary", styles["Heading3"]))
        elements.append(Spacer(1, 2 * mm))
        telemetry_rows = [
            ["Readings Recorded", str(telemetry_summary["reading_count"])],
            ["Total Duration", _val(telemetry_summary.get("total_duration_seconds"), " sec")],
            ["Average Intensity", _val(telemetry_summary.get("avg_intensity"), " / 100")],
            ["Average Temperature", _val(telemetry_summary.get("avg_temperature_c"), " °C")],
            ["Max Temperature", _val(telemetry_summary.get("max_temperature_c"), " °C")],
        ]
        telemetry_table = Table(telemetry_rows, colWidths=[70 * mm, 100 * mm])
        telemetry_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2F7")),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9.5),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(telemetry_table)
        elements.append(Spacer(1, 7 * mm))

    # Trainer Notes
    elements.append(Paragraph("Trainer Notes", styles["Heading3"]))
    elements.append(Spacer(1, 2 * mm))
    notes_text = assessment.notes or "No additional trainer notes recorded."
    elements.append(Paragraph(notes_text, styles["Normal"]))

    doc.build(elements)
    return buffer.getvalue()
