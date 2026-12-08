# Recipient-specific dossier assembly

This repository now has a conservative, local-only assembly scaffold for the Hex research workflow. It does not replace the existing pipeline or claim to implement the user's referenced Tremix/Tremux navigator.

## What was accessible before implementation

The accessible repository root contained `README.md`, `data/`, `hex_region_rollup.py`, `requirements.txt`, `sql/`, and `src/`. The accessible `data/` listing contained `ca_county_regions.csv`, `sample_dark_money_transactions.csv`, and `outputs/`. No file named for Baseline 92054, an inventory, or the Tremix/Tremux Command Navigator/Payload appeared in those listings. Thus the authoritative baseline, its recorded exclusions, the wider source inventory, and the navigator implementation remain **missing/not inspected**. The starter `config/inventory.json` records that limitation explicitly. A listing is not a complete audit of every repository path or external storage.

## Generate / inspect / export

From the repository root:

```bash
python -m src.dossier_builder recipients
python -m src.dossier_builder preview fppc
python -m src.dossier_builder build fppc
```

Supported recipient IDs: `fppc`, `irs`, `treasury`, `san_diego_da`, `grand_jury`. `preview` prints the intended scope, directory structure, and inclusion/exclusion decisions. `build` creates a local ZIP under `data/outputs/dossiers/`; it does not transmit or submit. An empty evidence index is expected until sources are independently verified and explicitly approved in the inventory.

For a Hex notebook, import `preview`, `dossier_files`, and `load_json` from `src.dossier_builder`; pass the resulting file bytes to a Hex download component. The optional Streamlit UI is in `src/dossier_app.py` and is installed separately using `requirements-ui.txt`.

## Fail-closed evidence controls

An item is exportable only when its path is inside the repository, the file exists, `verification_status` is exactly `verified`, `include_by_default` is `true`, and `recipient` appears in its explicit `recipient_scopes`. Defaults are all false. Do not change these fields merely to make a package non-empty. Preserve native originals; this builder only reads sources and writes derived ZIPs. Every included file receives a SHA-256 digest in the evidence index; this supports continuity, not proof of authenticity.

Do not treat mock data, generated scores, user-reported claims, allegations, or analytic outputs as established findings. Record source attribution, verification steps, conflicts, exclusions, and legal-review needs in the inventory before approval. The builder does not infer regulatory compliance or fabricate substitutes for missing material.

## Recipient tailoring

`config/recipients.json` governs scope and demographic-lens handling. FPPC is limited to document-based Levine Act/Political Reform Act subjects; demographic analysis and unverified complaint-volume claims are excluded. IRS and Treasury have no demographic lens. Treasury packages remain explicitly blocked for substantive use until the relevant office/program and its current guidance are identified. The San Diego DA and grand jury settings allow demographic context only conditionally, with documented relevance, provenance, and review.

## Baseline and integration boundary

Do not recreate, replace, or discard Baseline 92054. Add its authoritative file and recorded exclusions to the inventory only after it becomes accessible and is verified. The named navigator and Truth Engine 3.0 controls were not accessible, so this scaffold does not claim integration with them. Connect the existing navigator only after its real interface and governance controls are inspected; keep it in preview/validation mode. Transmission is intentionally absent and must remain a separate, explicitly authorized workflow.
