#!/usr/bin/env python3
"""Generate recipient-specific, local-only dossier previews and ZIP packages.

This utility assembles only explicitly mapped, verified inventory entries. It does
not conduct research, make legal findings, or transmit packages.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INVENTORY = ROOT / "config" / "inventory.json"
DEFAULT_RECIPIENTS = ROOT / "config" / "recipients.json"


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def safe_source(root: Path, relative: str | None) -> Path | None:
    if not relative:
        return None
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate if candidate.is_file() else None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def eligible_items(root: Path, inventory: dict[str, Any], recipient: str) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    selected: list[dict[str, Any]] = []
    excluded: list[dict[str, str]] = []
    for item in inventory.get("items", []):
        path = item.get("path")
        status = item.get("verification_status", "unspecified")
        approved = item.get("include_by_default") is True
        scopes = item.get("recipient_scopes", [])
        # Fail closed: source must exist, be explicitly approved, be verified,
        # and have an explicit mapping to this recipient.
        source = safe_source(root, path)
        reasons = []
        if not source:
            reasons.append("source_missing_or_path_invalid")
        if not approved:
            reasons.append("not_explicitly_approved_for_export")
        if status != "verified":
            reasons.append("verification_status_not_verified")
        if recipient not in scopes:
            reasons.append("no_explicit_recipient_scope_mapping")
        if reasons:
            excluded.append({"evidence_id": item.get("evidence_id", "unknown"), "reason": ";".join(reasons)})
            continue
        selected.append({**item, "_source": source})
    return selected, excluded


def dossier_files(root: Path, inventory: dict[str, Any], recipients: dict[str, Any], recipient: str) -> tuple[dict[str, bytes], dict[str, Any]]:
    settings = recipients["recipients"][recipient]
    selected, excluded = eligible_items(root, inventory, recipient)
    now = datetime.now(timezone.utc).isoformat()
    tree = settings["directory_tree"]
    files: dict[str, bytes] = {}
    def add(path: str, content: str | bytes) -> None:
        files[path] = content.encode("utf-8") if isinstance(content, str) else content

    scope_text = "\n".join([
        f"# Regulatory scope — {settings['label']}", "", settings["scope"], "",
        f"Demographic lens: {settings['demographic_lens']}",
        "This is a research assembly aid, not legal advice, an agency finding, or a submission.",
        "No material is transmitted by this tool.",
    ])
    add("01_scope/REGULATORY_SCOPE.md", scope_text)
    add("02_narrative/DOSSIER_NARRATIVE.md", "\n".join([
        f"# Draft dossier narrative — {settings['label']}", "",
        "> Draft assembly placeholder. No allegation, fact, or legal conclusion has been established by this export.", "",
        "## Purpose and scope", settings["scope"], "",
        "## Attributed allegations", "None entered in the starter inventory. Add only attributed statements with source citations; label them as allegations.", "",
        "## Established findings", "None established by this starter package.", "",
        "## Verified material", "No inventory items currently meet the fail-closed export criteria.", "",
        "## Unresolved matters", "Source verification, factual conflicts, jurisdiction, applicable intake rules, and legal review remain open unless separately documented.", "",
        "## Limitations", "Do not infer missing facts or treat mock data, analytic scores, or unverified statements as evidence.",
    ]))
    evidence_rows = []
    evidence_json = []
    for item in selected:
        source: Path = item["_source"]
        rel = PurePosixPath(item["path"])
        package_path = f"03_evidence/{item['evidence_id']}/{rel.name}"
        raw = source.read_bytes()
        add(package_path, raw)
        row = {key: value for key, value in item.items() if key != "_source"}
        row.update({"package_path": package_path, "sha256_at_assembly": sha256_file(source)})
        evidence_json.append(row)
        evidence_rows.append({"evidence_id": row.get("evidence_id"), "package_path": package_path,
                              "native_source_path": row.get("path"), "provenance": row.get("provenance"),
                              "verification_status": row.get("verification_status"),
                              "evidentiary_status": row.get("evidentiary_status"),
                              "sha256_at_assembly": row["sha256_at_assembly"]})
    csv_buffer = io.StringIO(newline="")
    columns = ["evidence_id", "package_path", "native_source_path", "provenance", "verification_status", "evidentiary_status", "sha256_at_assembly"]
    writer = csv.DictWriter(csv_buffer, fieldnames=columns)
    writer.writeheader()
    writer.writerows(evidence_rows)
    add("03_evidence/EVIDENCE_INDEX.csv", csv_buffer.getvalue())
    add("05_json_exports/evidence_index.json", json.dumps(evidence_json, indent=2, ensure_ascii=False) + "\n")
    metadata = {
        "schema_version": 1, "recipient_id": recipient, "recipient_label": settings["label"],
        "generated_at_utc": now, "generation_only_transmission_disabled": True,
        "baseline": inventory.get("baseline"), "included_evidence_count": len(selected),
        "excluded_inventory_count": len(excluded), "included_evidence": [x["evidence_id"] for x in selected],
        "excluded_items": excluded, "demographic_lens": settings["demographic_lens"],
        "required_sections": settings["required_sections"],
        "limitations": ["No legal review or submission occurred.", "No findings are asserted.", "Only explicitly verified and mapped sources can be included."],
    }
    add("05_json_exports/package_manifest.json", json.dumps(metadata, indent=2, ensure_ascii=False) + "\n")
    add("06_verification/VERIFICATION_STATUS.md", "# Verification status\n\n" +
        f"Package generated at {now}.\n\nIncluded items: {len(selected)}. Excluded inventory items: {len(excluded)}.\n\n" +
        "An empty evidence index means no source passed all export gates; it does not mean evidence was reviewed or that allegations are disproven. Hashes preserve package continuity, not authenticity.\n")
    excluded_lines = ["# Unresolved items and exclusions", "", "No inventory item is promoted to verified evidence by package generation.", ""]
    if inventory.get("baseline", {}).get("status") != "verified":
        excluded_lines.append("- Baseline 92054 is unavailable/unverified; recorded exclusions have not been independently reviewed or reconstructed.")
    excluded_lines += [f"- {entry['evidence_id']}: {entry['reason']}" for entry in excluded]
    add("06_verification/UNRESOLVED_ITEMS.md", "\n".join(excluded_lines) + "\n")
    add("07_legal_review/LEGAL_REVIEW_REQUIRED.md", "# Legal review required\n\nConfirm jurisdiction, applicable law, evidentiary rules, privacy/redaction obligations, and the receiving office's current submission guidance before any external use. This package is not transmitted.\n")
    if "08_demographic_context_if_applicable" in tree:
        add("08_demographic_context_if_applicable/README.md", "Demographic context is conditional, not presumed. Include only with documented source provenance, demonstrated relevance to the recipient's scope, and legal review. No demographic data is included by default.\n")
    add("README.md", f"# Local dossier package: {settings['label']}\n\nGenerated for preview/export only. No agency transmission is implemented.\n")
    return files, metadata


def preview(root: Path, inventory: dict[str, Any], recipients: dict[str, Any], recipient: str) -> dict[str, Any]:
    settings = recipients["recipients"][recipient]
    selected, excluded = eligible_items(root, inventory, recipient)
    return {"recipient_id": recipient, "recipient_label": settings["label"],
            "scope": settings["scope"], "demographic_lens": settings["demographic_lens"],
            "directory_tree": settings["directory_tree"], "eligible_evidence": [x["evidence_id"] for x in selected],
            "excluded_items": excluded, "baseline": inventory.get("baseline"), "transmission_enabled": False}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["recipients", "preview", "build"])
    parser.add_argument("recipient", nargs="?", help="Recipient key; required for preview/build")
    parser.add_argument("--inventory", type=Path, default=DEFAULT_INVENTORY)
    parser.add_argument("--recipients-config", type=Path, default=DEFAULT_RECIPIENTS)
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "outputs" / "dossiers")
    args = parser.parse_args(argv)
    inventory, recipients = load_json(args.inventory), load_json(args.recipients_config)
    if args.command == "recipients":
        print("\n".join(sorted(recipients["recipients"])))
        return 0
    if args.recipient not in recipients["recipients"]:
        parser.error("Provide a known recipient key. Run 'python -m src.dossier_builder recipients'.")
    if args.command == "preview":
        print(json.dumps(preview(ROOT, inventory, recipients, args.recipient), indent=2, ensure_ascii=False))
        return 0
    files, metadata = dossier_files(ROOT, inventory, recipients, args.recipient)
    args.output.mkdir(parents=True, exist_ok=True)
    filename = f"{args.recipient}-dossier-preview.zip"
    destination = args.output / filename
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in sorted(files.items()):
            archive.writestr(name, content)
    print(json.dumps({"package": str(destination), "included_evidence_count": metadata["included_evidence_count"],
                      "transmission_enabled": False}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
