# Integrity and quarantine status semantics

The integrity pilot reports technical observations only. It does not decide whether a record is evidence, a discovery obligation, privileged, legally sufficient, authentic, or suitable for a filing. Use the baseline governance protocol and authorized human/third-party review for those decisions. “Quarantine” here means the tool will not promote or package the item; it does not delete or alter it.

## Independent status dimensions

Never collapse these dimensions into a single green/verified badge:

- **Integrity status:** what this scan observed about bytes and an expected manifest.
- **Source-origin status:** whether source provenance and origin have been established by the prescribed process. The scanner sets this to `not_assessed_by_tool`.
- **Human vetting status:** governed review status. The scanner never promotes this.
- **Third-party review status:** governed external review status. The scanner never promotes this.
- **Legal/privilege status:** reserved for appropriate human legal review; never inferred by the scanner.

An identifiable public repository URL can be recorded as a provenance reference for later review. It does not, by itself, cause this tool to mark origin, authenticity, or legal status verified.

## File-level outcomes

| Integrity status | Meaning / handling |
|---|---|
| `snapshot_hash_only_manifest_not_compared` | SHA-256 computed for a snapshot; no independent comparison. Keep review pending. |
| `hash_matches_supplied_manifest_review_still_required` | Bytes match the supplied digest. This is not a source-authenticity or legal certification. |
| `quarantined_hash_mismatch` | Bytes differ from the supplied digest; hold for investigation. Preserve the source and report. |
| `quarantined_unlisted_source` | File is outside the expected manifest; hold until its source and inclusion are reviewed. |
| `quarantined_changed_during_read` | File metadata changed during hashing; repeat under controlled conditions. |
| `duplicate_hash_requires_review` | Identical bytes appear at multiple paths; this may be benign duplication, so review rather than silently deduplicate. |
| `quarantined_symlink_not_read` | Symlink was not followed or read. Resolve through the approved intake process. |

Every file report independently retains `source_origin_status`, `human_vetting_status`, `third_party_review_status`, and `legal_and_privilege_status`. A hash match never changes those fields. No file is automatically labeled “verified” or included in an output package.

## UI treatment

Display quarantined or held items with an amber/red hold state and a clear reason. Display a matching hash as “hash matches supplied manifest — review pending,” not “evidence verified.” Public-source references can have a separate “origin reference recorded” badge only after a person records the exact source URL, retrieval context, and source locator. Keep model-generated classifications advisory and preserve their provenance separately.

Transmission and dossier release remain disabled until the baseline governance process, recipient-scope review, privacy review, and explicit release authorization are satisfied.
