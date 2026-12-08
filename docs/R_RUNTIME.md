# Run the R figures

## Native R / RStudio

Install R, then ensure `Rscript --version` works in the terminal used for Python.
The figures use only base R/grDevices. Run `python run_all.py` for the entire
analysis. In RStudio, open `arran-ecological-assessment.Rproj` and run
`source("code/plot_report_figures.R")` after the cleaned data have been generated.

## Official WebR fallback

The validated build also supports R compiled to WebAssembly using the official
`webr` npm package. It requires Node.js and the package's runtime files. Install
the optional runtime into an ignored folder:

```bash
npm install --prefix .runtime webr@0.6.1
```

Set `WEBR_MODULE` to the absolute path of
`.runtime/node_modules/webr/dist/webr.mjs`, then run:

```bash
python run_all.py --r-engine webr
```

Use the usual environment-variable syntax for your shell. Native R requires
neither Node.js nor WebR. The actual executed engine and version are recorded
in `audit/r_execution.json` and `metadata/executed_environment.json`.
