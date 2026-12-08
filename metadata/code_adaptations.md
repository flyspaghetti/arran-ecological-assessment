# Code changes during repository consolidation

Scientific transformations and current analytical parameters were retained.

1. Workbook discovery by `rglob` was replaced with explicit paths for insects
   and birds/bats so older workbook copies cannot be selected by filesystem order.
2. The existing `document_data` export and helpers were extracted from the
   planning-board builder into `code/export_standard_tables.py`. The old HTML
   planning board and its README/requirements rewriting are not run.
3. The runner stages freshly generated CSVs into the resource, comparison and
   management stages. Previously separate frozen input copies are no longer
   required for these stages. Input transfers and hashes are recorded.
4. The final habitat-map builder reads the generated parcel, note and polygon
   files using consolidated relative paths, writing to `report_figures/`.
5. The existing R script adds a native-R runtime receipt. The WebR runner
   records the actual WebR/R version when that route is used.
6. A unified runner, report-value validator, file catalogue and packaging checks
   were added. Original input bytes are verified before and after execution.

Original script and input origins and copied-byte hashes appear in
`metadata/consolidation_sources.csv`. The repository records the adapted source
files themselves, so the exact executable revision is version-controlled.
