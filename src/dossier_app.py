"""Local preview UI for recipient-specific dossier ZIPs (optional Streamlit dependency)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st
from src.dossier_builder import DEFAULT_INVENTORY, DEFAULT_RECIPIENTS, dossier_files, load_json, preview

st.set_page_config(page_title="Dossier package preview", layout="wide")
st.title("Recipient-specific dossier packages")
st.warning("Local package generation only. Nothing is transmitted to any agency.")
inventory = load_json(DEFAULT_INVENTORY)
recipients = load_json(DEFAULT_RECIPIENTS)
recipient = st.selectbox("Recipient", sorted(recipients["recipients"]))
review = preview(ROOT, inventory, recipients, recipient)
st.subheader(review["recipient_label"])
st.write(review["scope"])
st.caption(f"Demographic lens: {review['demographic_lens']}")
st.json({"directory_tree": review["directory_tree"],
         "eligible_evidence": review["eligible_evidence"],
         "excluded_items": review["excluded_items"],
         "baseline": review["baseline"]})
if st.button("Build preview package"):
    files, metadata = dossier_files(ROOT, inventory, recipients, recipient)
    import io
    import zipfile
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, content in sorted(files.items()):
            archive.writestr(name, content)
    st.download_button("Download ZIP", buffer.getvalue(),
                       file_name=f"{recipient}-dossier-preview.zip",
                       mime="application/zip")
    st.success(f"Package assembled. {metadata['included_evidence_count']} evidence item(s) passed all gates.")
    st.info("No submission or agency transmission occurred.")
