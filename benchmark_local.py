"""Repeat the local pipeline on the synthetic images without any cloud requests."""
import csv
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from app import run_method, LOCAL
from verifier import equal

EXPECTED = {
    "Account Holder": "Alex Johnson", "Statement Period": "2026-12",
    "Opening Balance": Decimal("2000"), "Salary Deposit": Decimal("3800"),
    "Rent Payment": Decimal("1200"), "Groceries": Decimal("350"),
    "Utilities": Decimal("150"), "Closing Balance": Decimal("4100"),
    "Employee Name": "Alex Johnson", "Pay Period": "2026-12",
    "Monthly Net Salary": Decimal("5000")
}


def read_image(stem, condition):
    path = Path("research_dataset") / f"{stem}_{condition}.png"
    file = BytesIO(path.read_bytes())
    file.name = path.name
    return file


def main():
    rows = []
    for condition in ("clean", "blurred", "rotated", "low_resolution", "noisy", "low_contrast"):
        result = run_method(LOCAL, read_image("bank_statement", condition),
                            read_image("salary_certificate", condition))
        errors = [k for k, v in EXPECTED.items() if not equal(result["fields"][k], v)]
        hits = len(EXPECTED) - len(errors)
        print(condition, hits, "of", len(EXPECTED))
        rows.append([condition, hits, len(EXPECTED), round(result["seconds"], 3),
                     result["gap"] == 1200, " | ".join(errors)])
    with open("local_results.csv", "w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(["Condition","Correct","Fields","Seconds","Gap_detected","Incorrect_fields"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
