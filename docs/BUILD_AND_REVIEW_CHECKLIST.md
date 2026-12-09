# Two-blueprint build and review checklist

Use this checklist for planning and local testing. It does **not** authorize access to sensitive sources, cloud uploads, a legal conclusion, or external release. Keep both blueprints in dry-run mode.

## Blueprint A — Navigator loader / provenance report

- [ ] Define accepted file formats and required columns using synthetic fixtures.
- [ ] Require an explicit input path; reject paths outside the approved workspace.
- [ ] Preserve the input unchanged; write derivatives only into a separate working/output directory.
- [ ] Record source reference, retrieval time (if known), exact path, SHA-256, parser/version, and transformation steps without logging sensitive contents.
- [ ] Validate schema, required values, duplicate IDs, row counts, and malformed records.
- [ ] Route failures to a local quarantine/rejection report; never silently drop or rewrite them.
- [ ] Distinguish integrity checks (bytes match a recorded digest) from source authenticity and factual verification.
- [ ] Add synthetic tests for normal input, malformed input, missing columns, duplicates, unsafe paths, and hash mismatch.
- [ ] Keep network access and transmission out of scope. Do not add a remote fetcher or automatic upload.

## Blueprint B — recipient dossier skeleton

- [ ] Keep one skeleton per intended recipient; scope and exclusions must be explicit and separate.
- [ ] Start with empty evidence mappings and all inclusion approvals off.
- [ ] Separate sourced facts, attributed allegations, analysis, hypotheses, and unresolved questions.
- [ ] Include an evidence index with exact source reference, status, hash, and limitations; do not treat a hash as proof of authenticity.
- [ ] Keep quarantined, unverified, private, or out-of-scope material excluded by default.
- [ ] Include exclusions, unresolved items, privacy/redaction review, and legal/intake review sections.
- [ ] Do not generate rankings or labels that imply wrongdoing from incomplete or inferred links.
- [ ] Keep demographic context out unless specifically justified, authorized, and reviewed for the recipient and purpose.

## Local command and expected safety behavior

From the repository root, the existing dry-run command is:

```bash
python -m src.dossier_builder preview fppc
```

This command logs a preflight report locally. It is not the new repository-origin validator, and it does not inspect a local Git remote. It does not transmit data. The current controls identify the baseline and Navigator input as unavailable/pending; expect blocking holds. Do not invent files or hashes to clear them. The `build` command creates a local ZIP if all holds pass, so do not run it for this dry-run task.

A future repository provenance check should be separately designed to read-only inspect Git remotes and the pinned commit/archive metadata, compare against an owner-approved expected repository identity, and fail closed on mismatches. It must not clone arbitrary sources or download/run scripts automatically. A matching remote or checksum identifies a recorded state; it does not establish truth or authorization.

## Owner's release-readiness checklist — not delegated to the junior contributor

- [ ] Confirm the exact authoritative baseline and exclusion record through an independent, documented process.
- [ ] Confirm each native source, chain/provenance information, source mapping, and permitted use; investigate discrepancies without altering originals.
- [ ] Review all claims and relationship edges for attribution, corroboration, uncertainty, and potential harm; remove unsupported conclusions.
- [ ] Complete privacy, minimization, redaction, and access review. Keep personal/non-public data out of public GitHub and unapproved cloud workspaces.
- [ ] Have qualified counsel or an appropriate independent reviewer assess jurisdiction, recipient intake requirements, legal sufficiency, and risks before any external use.
- [ ] Ensure the intended recipient and purpose are authorized, and obtain a fresh human approval for the exact final artifact.
- [ ] Verify checksums on the final reviewed artifact and record who approved it, when, and for what destination.
- [ ] Keep transmission disabled unless a separate, explicit release process is designed and authorized. No calendar deadline overrides unresolved holds.

## Status note

These are planning instructions and checklists only. They do not claim that a Navigator loader, repository provenance validator, validated dossiers, or source verification has been implemented. Encryption and transmission are not part of this build phase.
