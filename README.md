# AI Credit Scoring Disparities in Canada: Real Data and a Simulated Scoring Test

Research project built from the literature review "Evaluating AI-Driven Credit
Scoring Disparities for New Immigrants and Gig-Economy Workers in Canada".

## The honesty boundary

No public data exists on real bank AI approvals, denials or scores in Canada.
This project therefore has two clearly separated parts:

- **Part A, real data:** Statistics Canada tables and published studies that
  measure the conditions scoring models meet (work, pay, wealth, debt,
  housing), plus fitted regression models on the grouped data.
- **Part B, simulation:** 20,000 invented applicants, calibrated to the Part A
  patterns, used to test whether the features of a traditional scoring model
  can create approval gaps between groups with the same true ability to
  repay. Every simulated result is labelled as simulation in the charts, the
  workbook and the report. Simulated approval rates are not real bank data.

## Deliverables

- `reports/AI_Credit_Scoring_Disparities_Canada_Research_Paper.pdf`:
  the research paper (abstract, research questions and hypotheses RQ1 to RQ9,
  methods, real data results, simulation design and results, discussion,
  limitations, conclusion, APA references, appendices with robustness).
- `reports/AI_Credit_Scoring_Canada_Data_and_Models.xlsx`:
  cleaned data, fitted model tables, sourced aggregates and simulation
  results, with a README and data log sheet.
- `figures/`: 11 charts (colour in charts only).
- `scripts/`: the full pipeline.
- `data/`: cleaned outputs only. The raw Statistics Canada tables are not in
  the repo: three of them are over GitHub's 100 MB file limit and the rest
  would add about 500 MB. Re-fetch them with `python3 scripts/download_data.py`.

## How to run

```
python3 scripts/run_all.py
```

Steps: download_data, clean_and_analyse_real, sourced_aggregates, simulation,
charts, build_workbook, build_report.

Analysis language: Python only (pandas, numpy, matplotlib, scikit-learn,
statsmodels, openpyxl, reportlab). R was not used; Rscript is not available
on the work machine, and no result depends on R.

Fixed seeds: simulation seed 42, bootstrap seed 7, robustness seeds 123,
2024 and 7. Train and test split 60/40, stratified by group.

## Main data sources

Statistics Canada tables, downloaded 30 October 2026 (no sign-in):

- [14-10-0472-01, Labour force characteristics of immigrants, annual](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410047201)
- [14-10-0072-01, Job permanency (permanent and temporary) by industry, annual](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410007201)
- [14-10-0027-01, Employment by class of worker, annual](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410002701)
- [14-10-0327-01, Labour force characteristics by gender and detailed age group, annual](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1410032701)
- [46-10-0074-01, Persons in core housing need, by tenure and sociodemographic characteristics](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=4610007401)
- [11-10-0016-01, Survey of Financial Security, assets and debts by age and family type](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1110001601)
- [36-10-0639-01, Distribution of household credit market debt (household credit liabilities)](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3610063901)
- [18-10-0004-01, Consumer Price Index](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000401) (downloaded for context; rent component checked)

The raw tables are not in this repo (see `data/` above). Run
`python3 scripts/download_data.py` to re-fetch them from Statistics Canada.

Other sources: Statistics Canada (2021) IMDB income trajectories; Statistics
Canada (2026a) wealth gap study; Statistics Canada (2026b) homeownership
trajectories; Hardy (2024) gig economy measurement; Equifax Canada Market
Pulse Q3 and Q4 2025 (published aggregates).

Benchmark study: Tweedle, Lafrance-Cooke, Oakes and Imecs (2023),
[Immigrant credit visibility: Access to credit over time in Canada](https://doi.org/10.25318/36280001202300900001-eng),
Statistics Canada and Equifax Canada
([read on the Statistics Canada site](https://www150.statcan.gc.ca/n1/pub/36-28-0001/2023009/article/00001-eng.htm)).
The study's PDF is not in this repo; the link above is the public copy.

## Status

Published on GitHub.
