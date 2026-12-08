# Lochranza ecological assessment: data and reproducible analysis

Bo Xiao · Professional Skills in Ecology and Evolution · December 2026

This project reproduces the survey summaries, spatial calculations, moth–plant
matches and five main figures used in the Arran working report. The assessment
compares two candidate hillsides near Lochranza on the Isle of Arran, Scotland.
Fieldwork was undertaken by the class survey teams in September 2026. Bo Xiao
and Yunyi Zhang sampled bracken on both hillsides, identified specimens and
organised the bracken data.

## Reproduce the analysis

1. Download this repository and the accompanying assessor input supplement.
   Extract the supplement into the project folder so that `raw/` is beside
   `run_all.py`. See [INPUTS.md](INPUTS.md).
2. Use Python 3.12 and install the pinned dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Install R and make `Rscript` available on PATH. The plotting script uses
   base R and grDevices. An alternative using official WebR is documented in
   [docs/R_RUNTIME.md](docs/R_RUNTIME.md).
4. From the project folder run:

   ```bash
   python run_all.py
   ```

The runner verifies source-file hashes, rebuilds cleaned data, stages new
outputs for each subsequent analysis, runs the R plots, checks agreement
between R and Python, and validates the report results. Original inputs are
read only. Cached source data are used, so the run does not refresh external
queries. Execution logs and validation results are saved under `audit/`.

To rerun only the R plots after a complete run, open the supplied `.Rproj` in
RStudio and execute `source("code/plot_report_figures.R")`.

## Find the files

| Path | Content |
|---|---|
| `raw/` | Original class workbooks, course boundaries, source map, cached GIS and historical records, and published host datasets; restored from the input supplement |
| `cleaned/` | Recomputed observation/event tables and Darwin Core term exports |
| `code/` | Field cleaning, descriptive/spatial analysis, R plotting and validation |
| `analysis/resource_links/` | Published larval food-plant associations matched to the field records |
| `analysis/site_comparison/` | Same three management strategies compared on both sites |
| `analysis/management/` | Recovered South source-map polygons, pressure/pond/plant joins, participant context and qualitative management judgments |
| `report_figures/` | The five main figure assets, in PNG, PDF and SVG formats |
| `metadata/` | File catalogue, input hashes, source register, runtime versions, references and report-output index |
| `audit/` | Processing decisions, crosschecks, full-run receipts and logs |

[metadata/report_output_index.csv](metadata/report_output_index.csv) maps the
report figures to their files and generators. [DATA_DICTIONARY.md](DATA_DICTIONARY.md)
explains identifiers, units, missing values, joins and spatial fields.
[metadata/file_catalogue.csv](metadata/file_catalogue.csv) records generated
table dimensions, columns and roles.

## What is computed

Python reads five explicitly named class workbooks, retaining workbook,
worksheet and Excel row identifiers. Sampling units remain specific to the
protocol. The analyses include individual sampling-point catches with and
without ticks; aquatic records with an explicit stream zero; bird visits and
classifier output states; camera image/date records; parcel/designation area
intersections; positional uncertainty in historical records; and published
host-plant associations matched to plants on the same hillside.

The South habitat paths are recovered from the supplied map PDF using its
embedded control points and its original legend. Their provisional status and
classification conflicts are retained in the outputs. The North field sketch
remains a separate source. Source code for every main analytical figure is
included.

The site/strategy and management tables contain **qualitative ecological
judgments** and their stated evidence. Their export is reproducible; they are
not fitted model predictions or numerical rankings. Human-authored/source
interpretations are identified in [docs/ANALYSIS_DECISIONS.md](docs/ANALYSIS_DECISIONS.md).

## Inputs, access and attribution

This public repository contains annotated analysis code, input metadata,
aggregate CSV results and two R-generated biological figures. Individual
course observations, original workbooks, source-map geometry and external
row-level occurrence data are supplied in the accompanying assessor input
supplement. They are restored or regenerated locally and excluded from Git.
The supplement also restores the nine frozen working-draft tables used for
validation. Supply **Arran_Assessor_Inputs_2026-12-08_v2.zip** alongside the
report through the course submission system. The public repository URL alone
provides code and summary-data access; the supplement enables the complete
source-to-figure run.

The file catalogue and output index describe the complete regenerated project.
Paths for detailed data and spatial figures become available after that run.
The standardised Darwin Core event/occurrence exports are generated locally
from the supplied source workbooks.
The original sources retain their own terms. In particular, preserve NBN
record-level licence/provider fields and the Woodland Trust attribution:
“Data reproduced with the permission of The Woodland Trust.” No new blanket
data licence is assigned. See [metadata/source_register.csv](metadata/source_register.csv)
and the source metadata in the supplement before changing repository visibility
or redistributing data.

The Darwin Core exports use standard event/occurrence terms and linked IDs.
Field dates, coordinates, measurement units, source rows and versioned inputs
support finding, understanding and reusing the data. Access arrangements are
described explicitly; the exports are CSV term tables rather than a certified
Darwin Core Archive.

## Reproduction coverage and remaining ecological work

The pipeline starts from the supplied workbooks and cached published data.
It reproduces all five main analytical figures and checks the numerical tables
against the working draft. It starts from the bird/bat group's classifier
results; rerunning BirdNET or BatDetect2 on original audio is outside this
pipeline because those recordings are not supplied here.

The pending full Phase I boundary review and definition of initial treatment
areas remain ecological/report tasks. The scripts preserve current provisional
map boundaries. The repository URL and final submission revision should be recorded in the
report. Deliver the input supplement through the course submission system.

## AI assistance

ChatGPT assisted with analysis planning, source searches, coding, data checks,
figure production, metadata and repository documentation. Bo Xiao must review
the code, interpretations and accompanying assessment against course rules and
acknowledge actual AI use in the submission. The report prose is not rebuilt
or edited by this repository pipeline.
