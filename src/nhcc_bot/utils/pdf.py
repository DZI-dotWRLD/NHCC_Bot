from io import BytesIO
from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas
from .formatting import human_dt_from_iso


def generate_confirmation_pdf(*, summary: str, start: str, end: str, attendee_email: str | None = None, lesson_type: str | None = None, duration_min: int | None = None) -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=LETTER)
    width, height = LETTER
    y = height - 72

    c.setFont("Helvetica-Bold", 16)
    c.drawString(72, y, "Lesson Booking Confirmation")
    y -= 24

    c.setFont("Helvetica", 12)
    start_h = human_dt_from_iso(start)
    end_h = human_dt_from_iso(end)

    lines = [
        f"Summary: {summary}",
        f"Start:   {start_h}",
        f"End:     {end_h}",
        f"Attendee: {attendee_email or 'N/A'}",
    ]
    if lesson_type:
        lines.insert(1, f"Type:    {lesson_type}")
    if duration_min:
        lines.insert(2, f"Duration: {duration_min} minutes")
    for line in lines:
        c.drawString(72, y, line)
        y -= 18

    c.showPage()
    c.save()
    buf.seek(0)
    return buf.read()
