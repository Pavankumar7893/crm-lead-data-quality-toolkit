"""Optional HubSpot CRM v3 contact upsert for a reviewed CSV export.

Set HUBSPOT_PRIVATE_APP_TOKEN in the environment. Never commit credentials.
Use a dedicated test portal first. This module does not send outreach.
"""
from __future__ import annotations

import csv
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

API_ROOT = "https://api.hubapi.com"


def to_hubspot_properties(row: dict[str, str]) -> dict[str, str]:
    mapping = {
        "firstname": "first_name",
        "lastname": "last_name",
        "email": "email",
        "company": "company",
        "jobtitle": "job_title",
        "website": "website",
    }
    return {
        destination: row.get(source, "").strip()
        for destination, source in mapping.items()
        if row.get(source, "").strip()
    }


class HubSpotClient:
    def __init__(self, token: str):
        if not token:
            raise ValueError("HUBSPOT_PRIVATE_APP_TOKEN is required.")
        self.token = token

    def request(self, method: str, path: str, payload: dict | None = None) -> dict:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(
            API_ROOT + path,
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {self.token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HubSpot HTTP {exc.code}: {detail}") from exc

    def upsert_by_email(self, properties: dict[str, str]) -> dict:
        email = properties.get("email")
        if not email:
            raise ValueError("Email is required for contact upsert.")
        result = self.request("POST", "/crm/v3/objects/contacts/search", {
            "filterGroups": [{
                "filters": [{"propertyName": "email", "operator": "EQ", "value": email}]
            }],
            "properties": ["email"],
            "limit": 1,
        })
        existing = result.get("results", [])
        body = {"properties": properties}
        if existing:
            contact_id = existing[0]["id"]
            updated = self.request("PATCH", f"/crm/v3/objects/contacts/{contact_id}", body)
            return {"action": "updated", "id": updated.get("id", contact_id)}
        created = self.request("POST", "/crm/v3/objects/contacts", body)
        return {"action": "created", "id": created.get("id")}


def sync_csv(csv_path: str | Path) -> dict:
    client = HubSpotClient(os.environ.get("HUBSPOT_PRIVATE_APP_TOKEN", ""))
    created = updated = 0
    with Path(csv_path).open("r", newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            outcome = client.upsert_by_email(to_hubspot_properties(row))
            if outcome["action"] == "created":
                created += 1
            else:
                updated += 1
    return {"created": created, "updated": updated}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Sync a reviewed CSV to HubSpot contacts.")
    parser.add_argument("csv_file", type=Path)
    args = parser.parse_args()
    print(json.dumps(sync_csv(args.csv_file), indent=2))
