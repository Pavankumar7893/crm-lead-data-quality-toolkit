# CRM Lead Data Quality Toolkit

A local-first GTM lead-operations utility for preparing prospect CSVs, maintaining clean contact data, and handing approved records to a CRM.

## GTM workflow

Prospecting export (for example, an Apollo or Clay CSV) → normalize fields → validate required values → deduplicate → create a review queue → optional HubSpot CRM handoff.

## Capabilities

- Maps common spreadsheet headers into a consistent contact schema.
- Normalizes names, whitespace, email casing, and phone formatting.
- Checks required fields and basic email/phone formats.
- Detects duplicate contacts using normalized email or phone.
- Separates clean records, records needing review, and duplicates.
- Creates auditable CSV and JSON summary outputs before CRM import.
- Includes an optional HubSpot CRM v3 contact upsert integration in `hubspot_sync.py`.
- Includes an importable n8n lead-intake workflow in `workflows/lead-intake-to-hubspot.json`.

## Tools and technologies

Python, CSV, JSON, HubSpot CRM REST API (optional integration), n8n (workflow template), Git/GitHub.

## Run locally

```bash
python crm_cleaner.py examples/raw_leads.csv --out-dir output
```

The tool runs locally and does not make external requests during CSV cleaning.

## Optional HubSpot integration

1. Use an authorised HubSpot test portal.
2. Create a private app with the minimum required contacts read/write scopes.
3. Set `HUBSPOT_PRIVATE_APP_TOKEN` in your environment; never commit tokens.
4. Review and clean the CSV before running `hubspot_sync.py` against an approved export.

```bash
python hubspot_sync.py output/cleaned_leads.csv
```

This integration upserts contacts by email. It is a project implementation template; it has not been connected to a live client CRM. Test in a sandbox portal first.

## n8n workflow

Import `workflows/lead-intake-to-hubspot.json` into n8n. Configure the HubSpot token through a secure credential/environment variable before use. The template validates basic lead fields, routes incomplete submissions for review, and passes complete records to HubSpot. The workflow is inactive by default.

## Data safety and limitations

- Sample contacts are fictional placeholders.
- No public prospect scraping, email sending, phone calls, or contact verification is performed.
- Basic syntax validation does not prove that an email address is deliverable.
- Review records before any CRM write operation.
- Use only contact data you are authorised to process.

## Tests

```bash
python -m unittest discover -s tests -v
```

Built as an independent portfolio project demonstrating lead-data hygiene, CRM readiness, integration patterns, and workflow automation fundamentals.
