# Example run (SYNTHETIC test data)

This folder holds one complete run of MEWS on SYNTHETIC test data, made with
`python -m mews run --synthetic --fast --no-bayes`, so you can see every output before running on real data.
Nothing in it is a research result. Open `reports/report.html` or `reports/report.pdf`, or point the dashboard at it
by copying the folder into `runs/`.

The run was made without the local AI models (they were not available in the build environment), so H5 shows as
"not testable" and the summaries come from templates. Check its files with `sha256sum -c SHA256SUMS` (or
`python -m mews verify-run <folder>` after copying it into `runs/`).
