# Code produced by Thomas Serdioukov.

from __future__ import annotations

import re

from .models import ExtractedFields


FIELD_PATTERNS = {
    "document_type": re.compile(r"document\s*type\s*:\s*(?P<value>.+)", re.IGNORECASE),
    "applicant_name": re.compile(r"applicant\s*:\s*(?P<value>.+)", re.IGNORECASE),
    "effective_date": re.compile(r"effective\s*date\s*:\s*(?P<value>\d{4}-\d{2}-\d{2})", re.IGNORECASE),
    "expiry_date": re.compile(r"expiry\s*date\s*:\s*(?P<value>\d{4}-\d{2}-\d{2})", re.IGNORECASE),
    "requested_amount": re.compile(r"requested\s*amount\s*:\s*\$?(?P<value>[\d,]+(?:\.\d{2})?)", re.IGNORECASE),
    "jurisdiction": re.compile(r"jurisdiction\s*:\s*(?P<value>.+)", re.IGNORECASE),
    "risk_rating": re.compile(r"risk\s*rating\s*:\s*(?P<value>low|medium|high)", re.IGNORECASE),
}


def extract_structured_fields(text: str) -> ExtractedFields:
    fields = ExtractedFields()
    for field_name, pattern in FIELD_PATTERNS.items():
        match = pattern.search(text)
        if not match:
            continue
        value = match.group("value").strip()
        if field_name == "requested_amount":
            setattr(fields, field_name, float(value.replace(",", "")))
        else:
            setattr(fields, field_name, value)

    fields.obligations = [
        match.group("value").strip()
        for match in re.finditer(r"obligation\s*:\s*(?P<value>.+)", text, re.IGNORECASE)
    ]
    return fields
