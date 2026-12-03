from io import BytesIO

from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

VIETNAMESE = "Điện áp được đo bằng thiết bị kỹ thuật."


def native_pdf(*, technical=False, extra_page=None, password=None) -> bytes:
    output = BytesIO()
    pdf = Canvas(output, encrypt=password)
    pdf.drawString(
        72,
        720,
        "The supply voltage is 3.50 V [12]."
        if technical
        else "The system measures voltage.",
    )
    if technical:
        pdf.drawString(72, 690, "Call the `read()` function.")
        pdf.drawString(72, 660, "E = m * c^2")
        pdf.setFont("Courier", 11)
        pdf.drawString(72, 620, "if ready:")
        pdf.drawString(72, 607, "    read()")
    pdf.showPage()
    pdf.drawString(72, 720, "Results appear in the final report.")
    pdf.showPage()
    if extra_page == "image":
        pdf.drawImage(ImageReader(_image()), 72, 450, width=300, height=250)
    if extra_page:
        pdf.showPage()
    pdf.save()
    return output.getvalue()


def _image() -> BytesIO:
    from PIL import Image

    data = BytesIO()
    Image.new("RGB", (32, 24), "#123456").save(data, format="PNG")
    data.seek(0)
    return data


def blank_pdf() -> bytes:
    output = BytesIO()
    pdf = Canvas(output)
    pdf.showPage()
    pdf.save()
    return output.getvalue()


class FixtureProvider:
    def __init__(self, drop=False):
        self.drop = drop

    def token_count(self, text: str) -> int:
        return len(text.split()) + 2

    def translate_batch(self, segments):
        import re

        return [
            VIETNAMESE
            + (
                " " + " ".join(re.findall(r"XQ[1-9]\d*", text))
                if not self.drop and "XQ" in text
                else ""
            )
            for text in segments
        ]
