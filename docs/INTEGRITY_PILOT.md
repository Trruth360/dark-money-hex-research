# Integrity pilot and two-module dossier skeleton

## Recommendation

Use the existing Hex/baseline workflow as the source of truth. This repository provides a local, read-only integrity pilot and two empty recipient-workflow definitions; it does not ingest a bulk dump, reconstruct the baseline, produce legal findings, or transmit a submission.

The initial modules are `grand_jury_referral` and `irs_review`. “Grand jury referral” is deliberately not called a subpoena: this tool cannot issue, authorize, or serve compulsory process. The IRS module is a routing and review skeleton, not a conclusion that a tax issue exists. Both remain disabled for transmission.

## Run the safe pilot

Use a local, access-controlled copy or a synthetic fixture—not a public GitHub commit—for sensitive source material. Do not point the command at the repository root or a folder containing unrelated private files. This scan reads regular files and computes SHA-256 values; it does not edit or copy the source tree. Hashes made by the scan are snapshot identifiers only. They do not prove source authenticity, chain of custody, or legal sufficiency.

First run the standard-library tests:

```bash
python -m unittest discover -s tests -v
```

Then scan a synthetic fixture or a designated read-only intake copy. Without an independently maintained expected manifest the result intentionally remains blocked:

```bash
python -m src.integrity_audit /path/to/controlled-intake --report /path/outside-intake/pilot-report.json
```

To compare against a manifest obtained and approved independently, use:

```bash
python -m src.integrity_audit /path/to/controlled-intake --expected-manifest /path/to/approved-manifest.json --report /path/outside-intake/pilot-report.json
```

Expected manifest format:

```json
{
  "schema_version": 1,
  "sources": [
    {"path": "native-file.csv", "sha256": "<64-character SHA-256 from the approved manifest>"}
  ]
}
```

The report is created exclusively (never overwritten) and must be outside the scanned source directory. A missing/invalid manifest, hash mismatch, missing or unlisted file, duplicate content, symlink, unreadable/unstable file, or empty input creates a hold. Even a clean comparison does not authorize release; `release_authorized` is always false.

## Pilot acceptance checks

1. Run tests on a clean checkout and record the Python version and test output.
2. Run against synthetic files first; confirm source bytes and timestamps are unchanged.
3. Run against a controlled copy of a small, approved data sample—not the only native copy.
4. Compare the output against an independently controlled expected manifest; do not generate the expected manifest from the same unverified scan and call that verification.
5. Deliberately test a changed file, missing file, extra file, duplicate, symlink, and report-path collision; each should block or report an explicit finding.
6. Review the report and holds manually. Keep raw reports local and access-controlled; hashes and filenames can themselves be sensitive metadata.
7. Do not enable a dossier build or transmission based solely on a successful hash check.

## Dossier data flow

`authoritative baseline (read-only) → approved intake copy → integrity report → source registry and extraction lineage → recipient crosswalk → human-reviewed draft → release review`

Preserve original bytes. Store normalization, OCR, calculations, entity matching, graph edges, and model suggestions as separate derivatives linked to source identifiers and precise locators. A model flag creates a review item; it must not overwrite a source, baseline interpretation, or approved rule. Missing and conflicting inputs remain explicit holds.

Each derived statement should carry: stable item ID; source evidence ID; exact page/row/field locator; extraction method/version; transformation or calculation rule/version; reviewer and status; recipient decision and rationale; limitations; and exclusion reason where applicable. Hashes authenticate byte equality to a recorded digest only, not the truth of a claim.

## Crosswalk rules

| Module | Include for review | Keep out / hold |
|---|---|---|
| Grand jury referral | Source-backed public-administration issue; attributed firsthand account; relevant chronology; clearly labeled analysis and limitations; narrowly stated request for independent review | Claims outside jurisdiction; unsupported inferences; demographic claims without documented relevance; assumptions that a complainant can issue a subpoena; private third-party details without review |
| IRS review | Records tied to a specific tax, exempt-organization, financial-reporting, or compliance question; reproducible calculations and source references | General campaign-finance or demographic material without a documented IRS nexus; inferred flows presented as transactions; claims of tax wrongdoing based only on association |

For both modules, record exclusions rather than deleting material from the master source registry. Verify the receiving office’s current scope and intake instructions before any external use. Obtain appropriate legal/privacy review.

## Current pilot boundary

The existing dossier builder remains fail-closed and its baseline, inventory pin, Navigator input, and native-source manifest must still be resolved using the authoritative materials. This pilot helper is intentionally separate from that builder; it does not make those controls pass. Do not put sensitive evidence, raw reports, credentials, or privileged work product into GitHub.
