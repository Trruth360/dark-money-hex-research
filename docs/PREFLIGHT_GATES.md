# Dossier preflight and safety gates

Run only the dry-run preview first:

```bash
python -m src.dossier_builder preview fppc
```

The current controls intentionally produce holds: the authoritative Baseline 92054 path/hash are not populated, the inventory SHA-256 pin is pending, and `data/team3_database_pull.json` plus verified baseline-linked source mappings have not been made available. Preview records those holds, excluded inventory entries, legal-review items, deterministic run status, and zero transmission actions. It does not assemble or export a package.

`build` performs the same preflight and exits blocked while any hold remains. Do not bypass holds, substitute source material, or populate hashes from guesses. Supply the authoritative files, verify their exact paths and SHA-256 values, update the control pin, map source documents with references and baseline linkage, and rerun preview. Stable graph identifiers use SHA-256 over canonical JSON through `stable_graph_id`; Python's process-randomized `hash()` is not used.

For FPPC, the profile excludes demographic analysis; preflight and the evidence eligibility check also reject demographic-tagged items/paths. No complaint-volume claim is generated. Local package building is not agency submission; no transmission implementation exists.
