import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from src.integrity_audit import audit_tree, write_report_exclusive


class IntegrityAuditTests(unittest.TestCase):
    def test_hashes_files_read_only_and_without_manifest_blocks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            source = root / "record.txt"
            source.write_bytes(b"native bytes\n")
            before = source.read_bytes()

            report = audit_tree(root)

            self.assertEqual(report["status"], "blocked_by_holds")
            self.assertFalse(report["release_authorized"])
            expected_hash = hashlib.sha256(b"native bytes\n").hexdigest()
            self.assertEqual(report["files"][0]["sha256"], expected_hash)
            self.assertEqual(report["files"][0]["integrity_status"], "snapshot_hash_only_manifest_not_compared")
            self.assertEqual(report["files"][0]["human_vetting_status"], "pending_governance_review")
            self.assertEqual(source.read_bytes(), before)
            self.assertTrue(any(hold["code"] == "no_authoritative_manifest" for hold in report["holds"]))

    def test_matching_hash_does_not_promote_review_or_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            source = root / "a.txt"
            source.write_text("actual", encoding="utf-8")
            manifest = Path(temp) / "expected.json"
            manifest.write_text(json.dumps({"schema_version": 1, "sources": [
                {"path": "a.txt", "sha256": hashlib.sha256(b"actual").hexdigest()},
            ]}), encoding="utf-8")

            report = audit_tree(root, manifest)
            entry = report["files"][0]

            self.assertEqual(entry["integrity_status"], "hash_matches_supplied_manifest_review_still_required")
            self.assertEqual(entry["source_origin_status"], "not_assessed_by_tool")
            self.assertEqual(entry["human_vetting_status"], "pending_governance_review")
            self.assertEqual(entry["third_party_review_status"], "pending_if_required_by_governance")
            self.assertEqual(entry["legal_and_privilege_status"], "not_assessed_by_tool")
            self.assertFalse(report["release_authorized"])

    def test_expected_manifest_detects_mismatch_and_unlisted_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            (root / "a.txt").write_text("actual", encoding="utf-8")
            (root / "extra.txt").write_text("extra", encoding="utf-8")
            manifest = Path(temp) / "expected.json"
            manifest.write_text(json.dumps({"schema_version": 1, "sources": [
                {"path": "a.txt", "sha256": "0" * 64},
                {"path": "missing.txt", "sha256": "1" * 64},
            ]}), encoding="utf-8")

            report = audit_tree(root, manifest)
            codes = {hold["code"] for hold in report["holds"]}
            statuses = {row["path"]: row["integrity_status"] for row in report["files"]}

            self.assertIn("sha256_mismatch", codes)
            self.assertIn("unlisted_source", codes)
            self.assertIn("expected_source_missing", codes)
            self.assertEqual(statuses["a.txt"], "quarantined_hash_mismatch")
            self.assertEqual(statuses["extra.txt"], "quarantined_unlisted_source")
            self.assertFalse(report["release_authorized"])

    def test_report_cannot_be_written_inside_scanned_tree_or_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            (root / "record.txt").write_text("x", encoding="utf-8")
            report = audit_tree(root)
            with self.assertRaises(ValueError):
                write_report_exclusive(root / "report.json", root, report)
            outside = Path(temp) / "report.json"
            write_report_exclusive(outside, root, report)
            with self.assertRaises(FileExistsError):
                write_report_exclusive(outside, root, report)

    def test_duplicate_content_is_a_hold_and_flagged_for_review(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            (root / "one.txt").write_text("same", encoding="utf-8")
            (root / "two.txt").write_text("same", encoding="utf-8")

            report = audit_tree(root)

            self.assertTrue(any(hold["code"] == "duplicate_content_hash" for hold in report["holds"]))
            self.assertTrue(all(row["integrity_status"] == "duplicate_hash_requires_review" for row in report["files"]))

    def test_symlink_is_not_followed_and_is_quarantined(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            outside = Path(temp) / "outside.txt"
            outside.write_text("do not read through link", encoding="utf-8")
            link = root / "linked.txt"
            try:
                link.symlink_to(outside)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation unavailable in this environment")

            report = audit_tree(root)

            self.assertTrue(any(row["status"] == "quarantined_symlink_not_read" for row in report["findings"]))
            self.assertTrue(any(hold["code"] == "symlink_encountered" for hold in report["holds"]))
            self.assertEqual(outside.read_text(encoding="utf-8"), "do not read through link")


if __name__ == "__main__":
    unittest.main()
