"""Checks for the VeriDoc synthetic USD templates."""
import re
from decimal import Decimal
from datetime import datetime

BANK = ("Account Holder", "Statement Period", "Opening Balance", "Salary Deposit",
        "Rent Payment", "Groceries", "Utilities", "Closing Balance")
CERT = ("Employee Name", "Pay Period", "Monthly Net Salary")


def parse(text, fields):
    result = {}
    for label in fields:
        hits = re.findall(r"^[ \t]*" + re.escape(label) + r"[ \t]*:[ \t]*(.*)$",
                          text, re.MULTILINE | re.IGNORECASE)
        value = hits[0].strip() if len(hits) == 1 else ""
        if label in fields[2:]:
            if re.fullmatch(r"\$\s*(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{2})?", value):
                value = Decimal(value[1:].strip().replace(",", ""))
            else:
                value = None
        elif label == fields[1]:
            for fmt in ("%B %Y", "%b %Y", "%m/%Y"):
                try:
                    value = datetime.strptime(value, fmt).strftime("%Y-%m")
                    break
                except ValueError:
                    continue
            else:
                value = None
        result[label] = value or None if isinstance(value, str) else value
    return result


def equal(a, b):
    if None in (a, b):
        return None
    if isinstance(a, str):
        return " ".join(a.casefold().split()) == " ".join(b.casefold().split())
    return a == b


def verify_documents(bank_text, salary_text):
    data = parse(bank_text, BANK) | parse(salary_text, CERT)
    name = equal(data[BANK[0]], data[CERT[0]])
    period = equal(data[BANK[1]], data[CERT[1]])
    opening, deposit, rent, groceries, utilities, closing = [data[k] for k in BANK[2:]]
    salary = data[CERT[2]]
    gap = expected = None
    if name and period and None not in (salary, deposit):
        gap = abs(salary - deposit)
    if None not in (opening, deposit, rent, groceries, utilities):
        expected = opening + deposit - rent - groceries - utilities
    missing = [k for k, v in data.items() if v is None]
    checks = {"Name": name, "Period": period, "Salary": equal(gap, 0),
              "Closing balance": equal(expected, closing), "All fields present": not missing}
    return dict(fields=data, checks=checks, missing=missing, gap=gap, expected=expected,
                balance_gap=abs(expected-closing) if None not in (expected, closing) else None)
