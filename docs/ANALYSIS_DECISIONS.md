# Processing decisions and scope

## Source selection and recording units

The five field-workbook paths are explicit in `code/build_analysis.py`.
Archived older versions are not searched or selected by directory order.
Every observation retains a stable `record_id` and source workbook, worksheet
and Excel row. A source row with habitat information but no plant name is
retained in the habitat table, accounting for the 69/68 North-row distinction.

The insect unit is a sampling point or trap-night; a bird point count is a
ten-minute visit. Acoustic summaries count positive species labels within
processing events. Mammal tables retain photo references and camera dates.
Aquatic repetitions were pooled within sites in the supplied result table.
These units are recorded explicitly in the dictionary.

DAFOR categories remain ordered descriptions. A recorded zero, a habitat that
was not sampled and an unavailable processing result remain separate states.
Spelling/synonym changes retain original labels and appear in
`audit/name_crosswalk.csv`; per-record actions are in
`audit/data_quality_actions.csv`.

## Spatial calculations

The original course KML polygons are used for North and South. Their separate
and combined versions must agree. Metric operations use EPSG:27700, while
exchange GeoJSON uses WGS84. SSSI geometry is checked against Arran Northern
Mountains, site code 90. AWI overlaps retain their historical inventory
category. Source metadata and retrieval dates accompany the input supplement.

NBN analysis uses the cached search pages, record identifiers, provider status,
dates and coordinate-uncertainty radius. The final source-row table and ATI
extract/derived row-level output stay outside Git. Aggregate results retain
source scope and attribution. The historical cut-off is 13 September 2026.

## Moth–plant and pressure joins

The published archives supply food-plant associations. Moth synonyms and
micro-moth account annotations are explicit source lookups in the resource
script. Matching records retain source row, matching level and field plant ID.
The next stage restricts plant records to the matching candidate parcel.
The pressure stage consolidates rhododendron species rows and target notes by
coordinate, then joins plants and aquatic events at exact supplied coordinates.

## Reviewed interpretation

The named feature groups, six management scenarios, source-map review actions,
historical-management notes and monitoring suggestions are encoded
interpretations. They can be regenerated as tables but are not statistical
estimates. Their assumptions and source references remain in separate columns.
`analysis/management/code/build_decisions.py` exports the reviewed judgments;
`finish_checkpoint.py` contains the explicit polygon review.

The participant account describes late rain during South bracken sampling and
closer/hurried final points. It is session context. No numerical correction to
catch or point-level weather assignment is invented from this account.

## Figure and result checks

R independently recomputes insect summaries, bird-visit label totals and the
aquatic matrix. Python compares those values with its own summaries.
`metadata/reference_results/` contains frozen tables from the delivered working
draft, used only by the final validation stage. Each preceding stage obtains
its inputs from source workbooks or newly generated upstream outputs.
