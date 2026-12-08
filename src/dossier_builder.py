#!/usr/bin/env python3
"""Fail-closed local dossier preview and package builder.

Preview is a dry-run preflight: it prints and logs all holds and does not create
an export package. Build is disabled until every control hold is cleared. Neither
command transmits data. No research or legal conclusions are generated here.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
INVENTORY_PATH = ROOT / "config/inventory.json"
RECIPIENTS_PATH = ROOT / "config/recipients.json"
CONTROLS_PATH = ROOT / "config/controls.json"
MAPPINGS_PATH = ROOT / "config/source_mappings.json"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stable_graph_id(namespace: str, values: Any) -> str:
    """Return a deterministic identifier; independent of process/hash seed."""
    canonical = json.dumps(values, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    digest = hashlib.sha256(f"{namespace}\0{canonical}".encode("utf-8")).hexdigest()
    return f"{namespace}:{digest[:24]}"


def contained_path(root: Path, relative: str | None) -> Path | None:
    if not relative:
        return None
    candidate = (root / relative).resolve()
    try:
        candidate.relative_to(root.resolve())
    except ValueError:
        return None
    return candidate


def validate_preflight(root: Path, inventory: dict[str, Any], controls: dict[str, Any],
                       recipient: str, recipients: dict[str, Any]) -> dict[str, Any]:
    holds: list[dict[str, str]] = []
    checks: list[dict[str, Any]] = []

    def check(name: str, passed: bool, detail: str) -> None:
        checks.append({"check": name, "passed": passed, "detail": detail})
        if not passed:
            holds.append({"hold": name, "detail": detail})

    expected_inv_path = controls.get("inventory_path")
    actual_inventory_path = INVENTORY_PATH.resolve()
    check("inventory_exact_path", expected_inv_path == "config/inventory.json" and
          actual_inventory_path == (root / "config/inventory.json").resolve(),
          f"expected={expected_inv_path!r}; actual=config/inventory.json")
    inv_hash = sha256_file(actual_inventory_path) if actual_inventory_path.is_file() else None
    pin_path = root / "config/inventory.sha256"
    pin = pin_path.read_text(encoding="utf-8").strip() if pin_path.is_file() else ""
    control_pin = controls.get("inventory_sha256")
    pinned_hash = control_pin if control_pin and control_pin != "PENDING_SHA256_PIN" else pin
    inv_hash_ok = bool(inv_hash and pinned_hash and len(pinned_hash) == 64 and inv_hash == pinned_hash)
    check("inventory_sha256_pin", inv_hash_ok,
          f"actual_sha256={inv_hash}; pinned_sha256={pinned_hash or 'missing/pending'}")

    baseline_path_value = controls.get("baseline_path")
    baseline_sha = controls.get("baseline_sha256")
    baseline_path = contained_path(root, baseline_path_value)
    baseline_exists = bool(baseline_path and baseline_path.is_file())
    baseline_actual_hash = sha256_file(baseline_path) if baseline_exists and baseline_path else None
    baseline_ok = bool(baseline_path_value and baseline_sha and len(str(baseline_sha)) == 64 and
                        baseline_exists and baseline_actual_hash == baseline_sha)
    check("baseline_exact_path_and_sha256", baseline_ok,
          f"baseline_id={controls.get('baseline_id')}; path={baseline_path_value!r}; actual_sha256={baseline_actual_hash}; expected_sha256={baseline_sha or 'missing'}")

    navigator_rel = controls.get("navigator_required_path")
    navigator_path = contained_path(root, navigator_rel)
    navigator_ok = bool(navigator_path and navigator_path.is_file())
    check("navigator_required_input", navigator_ok,
          f"required={navigator_rel!r}; status={'present' if navigator_ok else 'missing'}")

    source_manifest_rel = controls.get("baseline_sources_manifest_path")
    source_manifest_path = contained_path(root, source_manifest_rel)
    manifest_ok = False
    source_holds: list[str] = []
    if source_manifest_path and source_manifest_path.is_file():
        try:
            source_manifest = load_json(source_manifest_path)
            sources = source_manifest.get("sources", [])
            manifest_ok = source_manifest.get("status") == "verified" and bool(sources)
            if not sources:
                source_holds.append("no baseline-linked source records are mapped")
            for source in sources:
                rel = source.get("path")
                path = contained_path(root, rel)
                actual = sha256_file(path) if path and path.is_file() else None
                valid = (source.get("verification_status") == "verified" and path is not None and
                         path.is_file() and source.get("sha256") == actual and
                         bool(source.get("source_reference")) and bool(source.get("baseline_link")))
                if not valid:
                    source_holds.append(f"{source.get('evidence_id', 'unknown')}: missing, unverified, unpinned, or unmapped native source {rel!r}")
            manifest_ok = manifest_ok and not source_holds
        except (ValueError, OSError) as exc:
            source_holds.append(f"cannot read baseline source manifest: {exc}")
    else:
        source_holds.append(f"baseline-linked source manifest unavailable: {source_manifest_rel!r}")
    check("baseline_linked_native_sources", manifest_ok, "; ".join(source_holds) or "verified, SHA-256-pinned native mappings present")

    recipient_cfg = recipients["recipients"][recipient]
    demographic_leak = False
    if recipient == "fppc":
        for item in inventory.get("items", []):
            topics = {str(x).lower() for x in item.get("topics", [])}
            path_text = str(item.get("path") or "").lower()
            if item.get("demographic_lens") is True or "demographic" in topics or "demographic" in path_text:
                demographic_leak = True
                break
        check("fppc_demographic_exclusion", not demographic_leak,
              "no demographic-lens item is eligible for FPPC" if not demographic_leak else "demographic-lens item found in FPPC inventory; remove its mapping from this recipient")

    check("transmission_disabled", controls.get("transmission_enabled") is False and
          recipients.get("transmission_enabled") is False,
          "transmission remains disabled")
    return {
        "schema_version": 2,
        "run_type": "dry_run_preflight",
        "recipient_id": recipient,
        "recipient_label": recipient_cfg["label"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "ready" if not holds else "blocked_by_holds",
        "build_allowed": not holds,
        "transmission_actions": 0,
        "inventory": {"path": expected_inv_path, "actual_sha256": inv_hash, "pinned_sha256": pinned_hash},
        "baseline": {"id": controls.get("baseline_id"), "path": baseline_path_value,
                     "expected_sha256": baseline_sha, "actual_sha256": baseline_actual_hash},
        "checks": checks,
        "holds": holds,
        "included": [],
        "excluded": [{"evidence_id": x.get("evidence_id", "unknown"),
                      "reason": "not assembled during preview; candidate until verified/mapped/approved"}
                     for x in inventory.get("items", [])],
        "unresolved": [h["detail"] for h in holds],
        "legal_review": ["Confirm jurisdiction and current recipient intake requirements.",
                         "Review factual attribution, evidence status, privacy/redactions, and legal sufficiency before any external use."],
        "demographic_lens": recipient_cfg.get("demographic_lens"),
        "directory_tree": recipient_cfg.get("directory_tree", []),
    }


def eligible_items(root: Path, inventory: dict[str, Any], recipient: str,
                   profile: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    selected, excluded = [], []
    denied = {str(t).lower() for t in profile.get("excluded_topics", [])}
    for item in inventory.get("items", []):
        reasons = []
        source = contained_path(root, item.get("path"))
        topics = {str(x).lower() for x in item.get("topics", [])}
        if not source or not source.is_file():
            reasons.append("source_missing_or_invalid")
        if item.get("verification_status") != "verified":
            reasons.append("verification_status_not_verified")
        if item.get("include_by_default") is not True:
            reasons.append("not_explicitly_approved")
        if recipient not in item.get("recipient_scopes", []):
            reasons.append("recipient_scope_not_mapped")
        if topics & denied:
            reasons.append("recipient_excluded_topic")
        if recipient == "fppc" and (item.get("demographic_lens") is True or "demographic" in topics or "demographic" in str(item.get("path") or "").lower()):
            reasons.append("fppc_demographic_content_prohibited")
        expected = item.get("sha256")
        actual = sha256_file(source) if source and source.is_file() else None
        if not expected or actual != expected:
            reasons.append("source_sha256_missing_or_mismatch")
        if reasons:
            excluded.append({"evidence_id": item.get("evidence_id", "unknown"), "reason": ";".join(reasons)})
        else:
            selected.append({**item, "_source": source, "_sha256": actual})
    return selected, excluded


def dossier_files(root: Path, inventory: dict[str, Any], recipients: dict[str, Any], recipient: str) -> tuple[dict[str, bytes], dict[str, Any]]:
    settings = recipients["recipients"][recipient]
    selected, excluded = eligible_items(root, inventory, recipient, settings)
    files: dict[str, bytes] = {}

    def add(path: str, content: str | bytes) -> None:
        files[path] = content.encode("utf-8") if isinstance(content, str) else content

    add("01_scope/REGULATORY_SCOPE.md", f"# Regulatory scope — {settings['label']}\n\n{settings['scope']}\n\nDemographic lens: {settings['demographic_lens']}\n\nLocal assembly only; not legal advice, an agency finding, or a submission.\n")
    add("02_narrative/DOSSIER_NARRATIVE.md", "\n".join([
        f"# Draft dossier narrative — {settings['label']}", "",
        "> No allegation, fact, or legal conclusion is established by package generation.", "",
        "## Purpose and scope", settings["scope"], "",
        "## Attributed allegations", "None entered in the starter inventory. Attribute and cite any allegation; do not state it as a finding.", "",
        "## Established findings", "None established by this scaffold.", "",
        "## Verified material", "See evidence index; verification status is not a legal finding.", "",
        "## Unresolved matters", "See manifest and unresolved-items file. Missing inputs must not be substituted or synthesized.", "",
        "## Legal review", "Required before external use.",
    ]))
    evidence_json, evidence_rows = [], []
    for item in selected:
        source: Path = item["_source"]
        package_path = f"03_evidence/{item['evidence_id']}/{PurePosixPath(item['path']).name}"
        add(package_path, source.read_bytes())
        row = {k: v for k, v in item.items() if not k.startswith("_")}
        row.update({"package_path": package_path, "sha256_at_assembly": item["_sha256"]})
        evidence_json.append(row)
        evidence_rows.append({"evidence_id": row["evidence_id"], "package_path": package_path,
                              "native_source_path": row["path"], "source_reference": row.get("source_reference"),
                              "verification_status": row["verification_status"],
                              "evidentiary_status": row.get("evidentiary_status"),
                              "sha256_at_assembly": item["_sha256"]})
    stream = io.StringIO(newline="")
    fields = ["evidence_id", "package_path", "native_source_path", "source_reference", "verification_status", "evidentiary_status", "sha256_at_assembly"]
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader(); writer.writerows(evidence_rows)
    add("03_evidence/EVIDENCE_INDEX.csv", stream.getvalue())
    add("05_json_exports/evidence_index.json", json.dumps(evidence_json, indent=2, ensure_ascii=False) + "\n")
    manifest = {
        "schema_version": 2, "recipient_id": recipient, "recipient_label": settings["label"],
        "generated_at_utc": datetime.now(timezone.utc).isoformat(), "transmission_actions": 0,
        "included": [x["evidence_id"] for x in selected], "excluded": excluded,
        "unresolved": ["Baseline and preflight holds must be resolved before a package is authorized for external use."],
        "legal_review": ["Jurisdiction and intake guidance", "Attribution and verification", "Privacy/redaction and evidence handling"],
        "demographic_lens": settings["demographic_lens"],
    }
    add("05_json_exports/build_manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    add("06_verification/UNRESOLVED_ITEMS.md", "# Unresolved items\n\n" + "\n".join(f"- {x}" for x in manifest["unresolved"]) + "\n")
    add("07_legal_review/LEGAL_REVIEW_REQUIRED.md", "# Legal review required\n\n" + "\n".join(f"- {x}" for x in manifest["legal_review"]) + "\n")
    return files, manifest


def log_report(report: dict[str, Any]) -> Path:
    path = ROOT / "logs" / "dossier_preflight.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(report, ensure_ascii=False, sort_keys=True) + "\n")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["recipients", "preview", "build"])
    parser.add_argument("recipient", nargs="?")
    parser.add_argument("--inventory", type=Path, default=INVENTORY_PATH)
    parser.add_argument("--recipients-config", type=Path, default=RECIPIENTS_PATH)
    parser.add_argument("--controls", type=Path, default=CONTROLS_PATH)
    parser.add_argument("--output", type=Path, default=ROOT / "data/outputs/dossiers")
    args = parser.parse_args(argv)
    recipients = load_json(args.recipients_config)
    if args.command == "recipients":
        print("\n".join(sorted(recipients["recipients"])))
        return 0
    if args.recipient not in recipients["recipients"]:
        parser.error("Provide a known recipient key.")
    inventory = load_json(args.inventory)
    controls = load_json(args.controls)
    if args.command == "preview":
        report = validate_preflight(ROOT, inventory, controls, args.recipient, recipients)
        report["preview_log"] = str(log_report(report).relative_to(ROOT))
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0
    report = validate_preflight(ROOT, inventory, controls, args.recipient, recipients)
    if report["holds"]:
        print(json.dumps({"status": "build_blocked", "reason": "preflight holds remain; run preview and resolve holds using verified native inputs", "holds": report["holds"], "transmission_actions": 0}, indent=2))
        return 2
    files, manifest = dossier_files(ROOT, inventory, recipients, args.recipient)
    args.output.mkdir(parents=True, exist_ok=True)
    destination = args.output / f"{args.recipient}-dossier-preview.zip"
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in sorted(files.items()):
            archive.writestr(name, content)
    print(json.dumps({"status": "built_locally", "package": str(destination), "manifest": manifest, "transmission_actions": 0}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
