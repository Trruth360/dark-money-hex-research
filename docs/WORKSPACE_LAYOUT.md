# Workspace boundaries

- `config/`: controls, profiles, source mappings, and inventory hash pin.
- `data/candidates/`: unverified candidate material; never export directly.
- `data/working/`: derived/working analysis, separate from native originals.
- `data/outputs/dossiers/previews/`: intended location for reviewed dry-run artifacts.
- `data/outputs/dossiers/export_staging/`: reserved for locally built packages after preflight passes; not a transmission queue.
- `logs/`: append-only local preflight reports; protect access and retain according to policy.
- `quarantine/`: isolated material with integrity/provenance concerns; never include automatically.

The builder currently writes only preflight logs during `preview`. It blocks `build` while any required control is unresolved. Original source files remain in place.
