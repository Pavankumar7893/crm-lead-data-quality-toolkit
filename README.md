# CRM Lead Data Quality Toolkit

A lightweight, offline Python utility for preparing prospect/contact CSV files for CRM import.

## Features
- Maps common headers (such as `Contact Name`, `Email Address`, and `Mobile`) to a consistent schema.
- Normalizes whitespace, email casing, and phone formatting.
- Checks required fields and basic email/phone formats.
- Detects duplicate contacts by normalized email or phone.
- Writes clean, review, duplicate, and JSON summary reports.

## Requirements
- Python 3.10+
- Standard library only; no third-party packages

## Run
```bash
python crm_cleaner.py examples/raw_leads.csv --out-dir output
```

Outputs: `cleaned_leads.csv`, `needs_review.csv`, `duplicates.csv`, and `summary.json`.

## Quality rules
- `full_name` and `company` are required.
- At least one valid email or phone is required.
- Emails are lowercased and checked for basic syntax.
- Phones are stored as digits, retaining a leading `+` when supplied; 7–15 digits are accepted.
- Invalid rows are sent to review. Repeated normalized email/phone values are sent to the duplicate report; the first valid record is retained.

This checks formatting, not whether contact details are active. Review outputs before importing into a live CRM. The tool runs locally and does not send email, call contacts, scrape websites, or upload records.

## Tests
```bash
python -m unittest discover -s tests -v
```

Built as an independent portfolio project demonstrating CSV handling, normalization, validation, duplicate detection, and data-quality reporting. Sample records are synthetic placeholders.
