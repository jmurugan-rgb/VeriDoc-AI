from pathlib import Path
import pymupdf
from reportlab.pdfgen.canvas import Canvas
from verifier import BANK, CERT


def write(folder, name, fields, values):
    path = folder / name
    pdf = Canvas(str(path.with_suffix(".pdf")), pagesize=(612, 792))
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(48, 745, "BANK STATEMENT" if fields == BANK else "SALARY CERTIFICATE")
    pdf.setFont("Helvetica", 12)
    pdf.drawString(48, 704, "SYNTHETIC DOCUMENT - TEST ONLY")
    extra = [("Account Number", "XXXX1234")] if fields == BANK else [
        ("Employer", "Example Tech Inc."), ("Position", "Software Engineer"),
        ("Employment Status", "Full Time")]
    for i, (label, value) in enumerate(list(zip(fields, values)) + extra):
        if value is not None:
            pdf.drawString(48, 660-30*i, f"{label}: {value}")
    pdf.save()
    with pymupdf.open(path.with_suffix(".pdf")) as doc:
        doc[0].get_pixmap(dpi=200).save(str(path.with_suffix(".png")))


def generate_samples(folder=Path("samples")):
    folder.mkdir(exist_ok=True)
    person, month, pay = "Alex Johnson", "December 2026", "$3,800.00"
    for name, closing in [("bank_statement", "$4,100.00"), ("bank_wrong_balance", "$6,500.00")]:
        write(folder, name, BANK, [person, month, "$2,000.00", pay, "$1,200.00",
                                   "$350.00", "$150.00", closing])
    for name, values in {
        "certificate": [person, month, "$5,000.00"],
        "matching": [person, month, pay],
        "wrong_name": ["Sarah Smith", month, pay],
        "wrong_date": [person, "November 2026", pay],
        "missing": [person, month, None]
    }.items():
        write(folder, "salary_"+name, CERT, values)


if __name__ == "__main__":
    generate_samples()
    print("Generated seven synthetic PDF and PNG pairs.")
