# Junior contributor task: dry-run Navigator prototype

## Purpose

Build and test a **local, dry-run-only prototype** for loading synthetic or explicitly approved public sample data into the Navigator/dossier workflow. This is a technical learning task, not an investigation, source-authentication decision, or legal review.

## Access and boundaries

- Work only in the `dossier-repository-provenance-validator` branch and use synthetic fixtures or approved public sample data.
- Do not request, copy, download, or access the private baseline, non-public source files, credentials, personal information, or quarantined material.
- Do not upload research data to Hex, a hosted notebook, AI service, graph service, or other third party. Hex may be used only with synthetic data unless the owner has separately approved the exact data, workspace, access controls, retention, and terms.
- Do not change verification statuses, hashes, source references, recipient scopes, inclusion flags, or governance controls to make a run pass.
- Do not contact named people or organizations, make claims about them, or conduct external verification.
- Do not create a submission, transmit a package, publish findings, or merge to the default branch.
- Ask the project owner before expanding scope, installing dependencies, or changing files beyond the task.

## Work items

1. Read `docs/WORKSPACE_LAYOUT.md`, `docs/DOSSIER_ASSEMBLY.md`, and `config/controls.json`.
2. Sketch the loader interface and data flow before implementing it. It should accept an explicit input path, validate file type/schema, preserve the original, write only to a designated local working area, and produce a report of counts, rejected rows, and hashes. Never silently repair source records.
3. Keep the two dossier blueprints separate:
   - **Navigator/loader blueprint:** source manifest, immutable input reference, validation results, quarantine/rejection summary, transformation notes, and dry-run preview.
   - **Recipient dossier blueprint:** scope, evidence index, attributed material, unresolved items, exclusions, and review requirements. Keep it empty of real evidence until the owner completes source review and mapping.
4. Add unit tests using fabricated data for valid input, malformed rows, missing required columns, duplicate identifiers, path traversal attempts, hash mismatch, and fail-closed behavior.
5. Keep output local and marked `SYNTHETIC — NOT EVIDENCE` in test fixtures/reports. No actual evidence package or archive should be created as part of this task.
6. Report changed files, commands run, test results, assumptions, and anything not tested. Do not say a source is verified merely because its hash is stable.

## Done means

- The prototype is isolated to the feature branch.
- Tests use synthetic fixtures and confirm invalid inputs are rejected or quarantined without modifying originals.
- No real-source uploads, transmissions, or release decisions occurred.
- The owner reviews the diff and test output before any further use.

## Stop conditions

Stop and ask the owner if a task requires real source data, credentials, contacting anyone, legal interpretation, changing approval gates, publishing, or sending a package. A deadline is not a reason to bypass a hold.
