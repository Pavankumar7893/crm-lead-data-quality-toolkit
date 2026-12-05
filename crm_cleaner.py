#!/usr/bin/env python3
"""Prepare contact CSV files for human review before CRM import."""
from __future__ import annotations
import argparse, csv, json, re
from pathlib import Path

FIELDS = ["full_name", "company", "job_title", "email", "phone", "category", "source"]
ALIASES = {
    "full_name": {"full_name", "full name", "contact_name", "contact name", "name", "lead_name"},
    "company": {"company", "company_name", "company name", "organisation", "organization", "business"},
    "job_title": {"job_title", "job title", "title", "position", "role"},
    "email": {"email", "email_address", "email address", "e_mail", "work_email"},
    "phone": {"phone", "phone_number", "phone number", "mobile", "mobile_number", "telephone"},
    "category": {"category", "industry", "segment", "lead_category"},
    "source": {"source", "lead_source", "lead source", "origin"},
}
EMAIL_RE = re.compile(r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$", re.I)


def clean_text(value: object) -> str:
    return " ".join(str(value or "").strip().split())


def canonical_header(value: str) -> str:
    normalized = clean_text(value).replace("-", "_").lower()
    spaced = normalized.replace("_", " ")
    for field, aliases in ALIASES.items():
        if normalized in aliases or spaced in aliases:
            return field
    return ""


def normalize_email(value: str) -> str:
    return clean_text(value).lower()


def normalize_phone(value: str) -> str:
    raw = clean_text(value)
    digits = re.sub(r"\D", "", raw)
    return (("+" if raw.startswith("+") else "") + digits) if digits else ""


def map_row(headers: list[str], raw: dict[str, str]) -> dict[str, str]:
    record = {field: "" for field in FIELDS}
    for header in headers:
        field = canonical_header(header)
        if field and not record[field]:
            record[field] = clean_text(raw.get(header, ""))
    record["email"] = normalize_email(record["email"])
    record["phone"] = normalize_phone(record["phone"])
    return record


def process_rows(rows: list[dict[str, str]], headers: list[str]):
    clean, review, duplicates = [], [], []
    seen_email, seen_phone = {}, {}
    for row_no, raw in enumerate(rows, start=2):
        record = map_row(headers, raw)
        issues = []
        if not record["full_name"]: issues.append("missing full_name")
        if not record["company"]: issues.append("missing company")
        if record["email"] and not EMAIL_RE.fullmatch(record["email"]): issues.append("invalid email")
        phone_digits = re.sub(r"\D", "", record["phone"])
        if record["phone"] and not 7 <= len(phone_digits) <= 15: issues.append("invalid phone")
        if not record["email"] and not record["phone"]: issues.append("missing email and phone")
        if issues:
            review.append({"input_row": row_no, **record, "review_reasons": "; ".join(issues)})
            continue
        duplicate_of, matched_by = None, ""
        if record["email"] and record["email"] in seen_email:
            duplicate_of, matched_by = seen_email[record["email"]], "email"
        elif record["phone"] and record["phone"] in seen_phone:
            duplicate_of, matched_by = seen_phone[record["phone"]], "phone"
        if duplicate_of is not None:
            duplicates.append({"input_row": row_no, "duplicate_of_row": duplicate_of,
                               "matched_by": matched_by, **record})
            continue
        clean.append({"input_row": row_no, **record})
        if record["email"]: seen_email[record["email"]] = row_no
        if record["phone"]: seen_phone[record["phone"]] = row_no
    return clean, review, duplicates


def write_csv(path: Path, fields: list[str], rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(input_path: Path, output_dir: Path) -> dict:
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    with input_path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV must contain a header row.")
        headers, rows = list(reader.fieldnames), list(reader)
    output_dir.mkdir(parents=True, exist_ok=True)
    clean, review, duplicates = process_rows(rows, headers)
    write_csv(output_dir / "cleaned_leads.csv", ["input_row", *FIELDS], clean)
    write_csv(output_dir / "needs_review.csv", ["input_row", *FIELDS, "review_reasons"], review)
    write_csv(output_dir / "duplicates.csv", ["input_row", "duplicate_of_row", "matched_by", *FIELDS], duplicates)
    summary = {"input_file": input_path.name, "rows_received": len(rows), "cleaned": len(clean),
               "needs_review": len(review), "duplicates": len(duplicates),
               "note": "Basic format checks only; contact details are not externally verified."}
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean and validate a CRM lead CSV before import.")
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("--out-dir", type=Path, default=Path("crm_output"))
    args = parser.parse_args()
    try:
        summary = run(args.input_csv, args.out_dir)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(summary, indent=2))
    print(f"Files written to: {args.out_dir.resolve()}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
