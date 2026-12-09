#!/usr/bin/env python3
"""Read-only source-tree integrity pilot with conservative review states.

This tool inventories and hashes files under an explicitly supplied directory.
It does not modify, copy, upload, classify as authentic, or package source files.
A matching hash is a byte comparison to a supplied manifest—not certification
of source origin, factual accuracy, admissibility, privilege, or legal status.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _valid_relative_path(value: Any) -> bool:
    if not isinstance(value, str) or not value or "\\" in value:
        return False
    candidate = PurePosixPath(value)
    return not candidate.is_absolute() and all(part not in ("", ".", "..") for part in candidate.parts)


def _load_expected(path: Path) -> tuple[dict[str, str] | None, str | None]:
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return None, f"cannot_read_expected_manifest:{type(exc).__name__}"
    if not isinstance(document, dict) or document.get("schema_version") != 1 or not isinstance(document.get("sources"), list):
        return None, "invalid_expected_manifest_schema"
    expected: dict[str, str] = {}
    for row in document["sources"]:
        if not isinstance(row, dict):
            return None, "invalid_expected_manifest_entry"
        rel, digest = row.get("path"), row.get("sha256")
        if not _valid_relative_path(rel) or not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdefABCDEF" for c in digest):
            return None, "invalid_expected_manifest_entry"
        if rel in expected:
            return None, "duplicate_path_in_expected_manifest"
        expected[rel] = digest.lower()
    return expected, None


def audit_tree(root: Path, expected_manifest: Path | None = None) -> dict[str, Any]:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("input root must be a directory")

    holds: list[dict[str, str]] = []
    findings: list[dict[str, str]] = []
    files: list[dict[str, Any]] = []
    hashes: dict[str, list[str]] = {}
    expected: dict[str, str] | None = None

    if expected_manifest is None:
        holds.append({"code": "no_authoritative_manifest", "detail": "Hashes are a new snapshot only; no source-integrity comparison is possible."})
    else:
        expected, error = _load_expected(expected_manifest)
        if error:
            holds.append({"code": "expected_manifest_invalid", "detail": error})

    for current, dirs, names in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        kept_dirs = []
        for name in sorted(dirs):
            path = current_path / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                findings.append({"path": rel, "status": "quarantined_symlink_not_followed"})
                holds.append({"code": "symlink_encountered", "detail": rel})
            else:
                kept_dirs.append(name)
        dirs[:] = kept_dirs
        for name in sorted(names):
            path = current_path / name
            rel = path.relative_to(root).as_posix()
            if path.is_symlink():
                findings.append({"path": rel, "status": "quarantined_symlink_not_read"})
                holds.append({"code": "symlink_encountered", "detail": rel})
                continue
            try:
                before = path.stat(follow_symlinks=False)
                if not stat.S_ISREG(before.st_mode):
                    findings.append({"path": rel, "status": "quarantined_not_regular_file"})
                    holds.append({"code": "non_regular_file", "detail": rel})
                    continue
                digest = sha256_file(path)
                after = path.stat(follow_symlinks=False)
            except OSError as exc:
                findings.append({"path": rel, "status": "quarantined_read_error"})
                holds.append({"code": "file_read_error", "detail": f"{rel}:{type(exc).__name__}"})
                continue

            stable = (before.st_size, before.st_mtime_ns, before.st_ino) == (after.st_size, after.st_mtime_ns, after.st_ino)
            pinned = expected.get(rel) if expected is not None else None
            if not stable:
                integrity_status = "quarantined_changed_during_read"
                holds.append({"code": "file_changed_during_read", "detail": rel})
            elif expected is None:
                integrity_status = "snapshot_hash_only_manifest_not_compared"
            elif pinned is None:
                integrity_status = "quarantined_unlisted_source"
                holds.append({"code": "unlisted_source", "detail": rel})
            elif pinned != digest:
                integrity_status = "quarantined_hash_mismatch"
                holds.append({"code": "sha256_mismatch", "detail": rel})
            else:
                integrity_status = "hash_matches_supplied_manifest_review_still_required"

            files.append({
                "path": rel,
                "size_bytes": after.st_size,
                "sha256": digest,
                "integrity_status": integrity_status,
                "source_origin_status": "not_assessed_by_tool",
                "human_vetting_status": "pending_governance_review",
                "third_party_review_status": "pending_if_required_by_governance",
                "legal_and_privilege_status": "not_assessed_by_tool",
            })
            hashes.setdefault(digest, []).append(rel)

    if not files:
        holds.append({"code": "empty_input", "detail": "No regular source files were found."})
    if expected is not None:
        for rel in sorted(set(expected) - {entry["path"] for entry in files}):
            holds.append({"code": "expected_source_missing", "detail": rel})
    for digest, paths in sorted(hashes.items()):
        if len(paths) > 1:
            duplicate_paths = sorted(paths)
            holds.append({"code": "duplicate_content_hash", "detail": ",".join(duplicate_paths)})
            for entry in files:
                if entry["path"] in duplicate_paths:
                    entry["integrity_status"] = "duplicate_hash_requires_review"

    return {
        "schema_version": 1,
        "run_type": "read_only_integrity_pilot",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "input_root_label": root.name,
        "source_files_read_only": True,
        "source_files_modified": False,
        "external_transmission": False,
        "authenticity_or_legal_sufficiency_claim": False,
        "expected_manifest_supplied": expected_manifest is not None,
        "status": "blocked_by_holds" if holds else "snapshot_checks_passed",
        "release_authorized": False,
        "files": sorted(files, key=lambda row: row["path"]),
        "findings": sorted(findings, key=lambda row: row["path"]),
        "holds": holds,
    }


def write_report_exclusive(report_path: Path, input_root: Path, report: dict[str, Any]) -> None:
    destination = report_path.resolve()
    root = input_root.resolve()
    try:
        destination.relative_to(root)
    except ValueError:
        pass
    else:
        raise ValueError("report must be outside the scanned source directory")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_dir", type=Path, help="explicit directory to scan; files are read only")
    parser.add_argument("--expected-manifest", type=Path, help="independently maintained JSON manifest; never generated by this scan")
    parser.add_argument("--report", type=Path, help="new JSON report path outside source_dir; existing files are never overwritten")
    args = parser.parse_args(argv)
    try:
        report = audit_tree(args.source_dir, args.expected_manifest)
        if args.report:
            write_report_exclusive(args.report, args.source_dir, report)
        print(json.dumps(report, indent=2, ensure_ascii=False))
    except (OSError, ValueError) as exc:
        print(json.dumps({"status": "error", "detail": str(exc), "release_authorized": False}), file=sys.stderr)
        return 2
    return 0 if report["status"] == "snapshot_checks_passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
