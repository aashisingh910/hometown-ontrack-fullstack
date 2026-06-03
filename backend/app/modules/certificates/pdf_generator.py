import io
import uuid
from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

from ...core.config import settings, UPLOAD_PATH


ORANGE = colors.HexColor("#E87525")
BLUE = colors.HexColor("#123C69")
BROWN = colors.HexColor("#5A3825")
BEIGE = colors.HexColor("#F7EFE5")
GREEN = colors.HexColor("#1F8A5B")
GRAY = colors.HexColor("#6B7280")


def generate_certificate_pdf(
    employee_name: str,
    employee_id: str,
    store_name: str,
    course_title: str,
    score: float,
    certificate_code: str,
    issued_at: datetime,
) -> tuple[str, str]:
    """Generate PDF, save to disk. Returns (file_path, public_url)."""
    filename = f"{certificate_code}.pdf"
    dest_dir = UPLOAD_PATH / "certificates"
    dest_dir.mkdir(parents=True, exist_ok=True)
    file_path = str(dest_dir / filename)

    doc = SimpleDocTemplate(
        file_path,
        pagesize=landscape(A4),
        leftMargin=30 * mm,
        rightMargin=30 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    center = ParagraphStyle("center", alignment=TA_CENTER, fontName="Helvetica")

    def heading(text, size, color=BLUE, bold=True):
        style = ParagraphStyle(
            "h",
            alignment=TA_CENTER,
            fontName="Helvetica-Bold" if bold else "Helvetica",
            fontSize=size,
            textColor=color,
            spaceAfter=4,
        )
        return Paragraph(text, style)

    story = [
        Spacer(1, 10 * mm),
        heading("HomeTown India", 26),
        heading("KARMYOGI WORKFORCE APP", 11, color=GRAY, bold=False),
        Spacer(1, 5 * mm),
        HRFlowable(width="60%", thickness=3, color=ORANGE, spaceAfter=8),
        heading("CERTIFICATE OF ACHIEVEMENT", 12, color=GRAY, bold=False),
        heading("This is to certify that", 14, color=GRAY, bold=False),
        Spacer(1, 4 * mm),
        heading(employee_name, 32, color=BROWN),
        heading(f"Employee ID: {employee_id}  |  {store_name}", 12, color=GRAY, bold=False),
        Spacer(1, 4 * mm),
        heading("has successfully completed", 14, color=GRAY, bold=False),
        heading(course_title, 24),
        Spacer(1, 4 * mm),
        heading(f"Score: {score:.0f}%", 16, color=GREEN),
        heading(f"Issued on: {issued_at.strftime('%d %B %Y')}", 12, color=GRAY, bold=False),
        Spacer(1, 2 * mm),
        heading(f"Certificate Code: {certificate_code}", 10, color=GRAY, bold=False),
        Spacer(1, 6 * mm),
        HRFlowable(width="100%", thickness=1, color=BEIGE, spaceAfter=6),
        heading("HomeTown India Pvt. Ltd. — Authorized Signatory", 11, color=BROWN, bold=False),
    ]

    doc.build(story)
    public_url = f"{settings.BASE_URL}/uploads/certificates/{filename}"
    return file_path, public_url
