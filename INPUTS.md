# Restore the assessor input supplement

Extract the supplement ZIP into the repository root. Use `Arran_Assessor_Inputs_2026-12-08_v2.zip`. It contains a top-level
`raw/` directory and `metadata/reference_results/` validation tables. The resulting paths must include:

- `raw/vegetation/event_ipt_VegGroup_v2.xlsx`
- `raw/insects/Insect (Non-Aquatic Invertebrate Group)/COMBINED INSECT DATA COPY.xlsx`
- `raw/birds_bats/event_ipt_template_v2_example_data (2).xlsx`
- `raw/bog/Excel Bog (1).xlsx`
- `raw/mammals/event_ipt_MamGroup.xlsx`
- `raw/maps/proposed_northsite.kml`, `proposed_southsite.kml`, `proposed_sites.kml`
- `raw/vegetation/Figs/Method map 1.pdf`
- `raw/deskstudy/` containing the GIS extracts and twenty NBN query pages used
  by `metadata/nbn_retrieval_manifest.json`
- `raw/published_hosts/moth_traits_2024.zip` and `dbif_data.zip`

The runner checks every input against [metadata/input_manifest.csv](metadata/input_manifest.csv)
before running and again after completion. A missing or different file stops
the pipeline with its path. Keep the original supplement unchanged; updating
an input should be a documented new analytical revision.

The supplement is for authorised course/assessment use. Keep provider terms,
citations and attribution with it. `raw/` is excluded from Git by default. The
assessor needs the supplement to reproduce the full analysis from source.

The nine reference tables are restored under `metadata/reference_results/`.
They are checked by hash, and are used only after the analysis for comparison
with the working draft. They do not supply computed results to earlier stages.
