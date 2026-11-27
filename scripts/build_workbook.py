"""Build the Excel workbook from cleaned outputs. One sheet per dataset,
a Models sheet with every fitted model table, simulation sheets, and a
README / data log sheet. All simulation sheets are labelled as simulation."""
import json, os, glob
import pandas as pd
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLEAN = os.path.join(ROOT, "data", "clean")
OUT = os.path.join(ROOT, "reports", "AI_Credit_Scoring_Canada_Data_and_Models.xlsx")

LOG = [
    ["Project", "AI-Driven Credit Scoring Disparities for New Immigrants and Gig-Economy Workers in Canada: data analysis and simulated scoring test"],
    ["Author", "Munzeleen Sarwar"],
    ["Download date", "30 October 2026"],
    ["Analysis language", "Python (pandas, numpy, matplotlib, scikit-learn, statsmodels, openpyxl, reportlab). R was not used: Rscript is not available on the work machine."],
    ["Important", "Sheets named SIM_ contain simulated data only. No sheet contains real bank approval or credit score data. No public source for real bank AI approvals by group exists in Canada."],
    ["", ""],
    ["Table / source", "Title, filters used, rows in cleaned sheet"],
    ["14-10-0472-01", "Labour force characteristics of immigrants, annual. Filters: Canada and regions, age 25 to 54, total gender for national sheet, country of birth total, Statistics = Estimate. Raw file 253,749 rows; regression cells sheet has one row per year x region x sex x status cell."],
    ["14-10-0072-01", "Job permanency by industry, annual. Filters: Canada, total gender and by sex, age 15 and over, total employees all industries. Temporary share computed from Temporary / Total employees."],
    ["14-10-0027-01", "Employment by class of worker, annual. Filters: Canada, total gender, total employed all industries. Self-employed share computed."],
    ["14-10-0327-01", "Labour force characteristics by gender and detailed age group, annual. NOTE: in the original plan this table was expected to hold job permanence. It does not. It was used only for the part-time share of employment, Canada, age 15 and over. Job permanence came from 14-10-0072-01 and class of worker from 14-10-0027-01."],
    ["46-10-0074-01", "Persons in core housing need, by tenure and sociodemographic characteristics. Filters: Canada excluding territories, total tenure, in core housing need, immigrant status groups. Immigrant split is available for 2021 and 2022 in this table, not 2018. Published 95 percent confidence bounds are included."],
    ["11-10-0016-01", "Survey of Financial Security, assets and debts by age and family type. Filters: Canada, all family types, Estimate. This public table has NO immigrant status breakdown, so immigrant wealth figures are taken from the published study in Sourced_Aggregates."],
    ["36-10-0639-01", "Household credit liabilities, seasonally adjusted, December values. Total, credit cards, residential mortgages."],
    ["18-10-0004-01", "Consumer Price Index. Downloaded and checked. Not used in the final report because the rent series added no group breakdown. Recorded here for completeness."],
    ["Published studies", "Statistics Canada 2026a wealth gap study (SFS 2016, 2019, 2023); Statistics Canada 2026b homeownership trajectories; Tweedle et al. 2023 credit visibility (full PDF read); Hardy 2024 gig economy measurement; Statistics Canada 2021 IMDB income trajectories. See Sourced_Aggregates sheet for every figure and its source."],
    ["Equifax Canada", "Market Pulse Q3 2025 (released 26 Nov 2025) and Q4 2025 (released 24 Feb 2026). Published aggregates only, recorded in Sourced_Aggregates."],
    ["Simulation", "20,000 simulated applicants, 5 groups of 4,000, main seed 42, train 12,000 and test 8,000 (stratified by group). Robustness seeds 123, 2024 and 7. Ground truth uses income, debt-to-income, expense burden and reliability only."],
]

def add_sheet(writer, name, df, title=None):
    df.to_excel(writer, sheet_name=name, index=False, startrow=1 if title else 0)
    ws = writer.sheets[name]
    if title:
        ws.cell(row=1, column=1, value=title).font = Font(bold=True, size=12)
    hdr_row = 2 if title else 1
    for c in range(1, len(df.columns) + 1):
        cell = ws.cell(row=hdr_row, column=c)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E79")
        ws.column_dimensions[get_column_letter(c)].width = 20
    ws.freeze_panes = ws.cell(row=hdr_row + 1, column=1).coordinate

def main():
    with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
        log = pd.DataFrame(LOG, columns=["Item", "Detail"])
        log.to_excel(writer, sheet_name="README_Data_Log", index=False)
        ws = writer.sheets["README_Data_Log"]
        ws.column_dimensions["A"].width = 22; ws.column_dimensions["B"].width = 150
        for r in ws.iter_rows(min_row=1, max_row=1):
            for cell in r:
                cell.font = Font(bold=True, color="FFFFFF"); cell.fill = PatternFill("solid", fgColor="1F4E79")

        def load(name):
            return pd.read_csv(os.path.join(CLEAN, name))
        add_sheet(writer, "LFS_Immigrant_25_54", load("lfs_immigrant_canada_25_54.csv"),
                  "Table 14-10-0472-01, Canada, age 25 to 54, rates and levels by landing period")
        add_sheet(writer, "LFS_Gaps", load("lfs_immigrant_gaps.csv"),
                  "Gaps in percentage points vs Canadian-born, computed in code")
        # Models sheet: all real-data fitted models stacked with labels
        frames = []
        for f, label in [("model_lfs_employment_rate.csv", "OLS (WLS) employment rate gap, grouped LFS cells, 2006 to 2025"),
                         ("model_lfs_unemployment_rate.csv", "OLS (WLS) unemployment rate gap, grouped LFS cells, 2006 to 2025"),
                         ("model_lfs_employment_rate_2019_2025.csv", "OLS (WLS) employment rate gap, 2019 to 2025 only"),
                         ("model_lfs_unemployment_rate_2019_2025.csv", "OLS (WLS) unemployment rate gap, 2019 to 2025 only"),
                         ("model_temp_share_by_sex.csv", "OLS trend model, temporary share by sex (year centred on 2011)"),
                         ("model_core_housing_lpm.csv", "Weighted linear probability model, core housing need (coefficients in percentage points). Counts are population estimates, so p-values are not survey design based.")]:
            d = load(f); d.insert(0, "Model", label); frames.append(d)
        add_sheet(writer, "Models_Real_Data", pd.concat(frames, ignore_index=True),
                  "Fitted models on real grouped data (statsmodels). Full tables also in the report appendix.")
        add_sheet(writer, "NonStandard_Work", load("nonstandard_shares.csv"),
                  "Temporary, self-employed and part-time shares of employment, Canada (%)")
        add_sheet(writer, "Core_Housing_Need", load("core_housing_need.csv"),
                  "Table 46-10-0074-01, with published 95 percent confidence bounds")
        add_sheet(writer, "Housing_By_Tenure", load("core_housing_by_tenure.csv"),
                  "Core housing need by tenure, recent immigrants vs non-immigrants")
        add_sheet(writer, "SFS_General", load("sfs_general.csv"),
                  "Table 11-10-0016-01, Survey of Financial Security, all families (no immigrant split in the public table)")
        add_sheet(writer, "Household_Credit", load("household_credit_december.csv"),
                  "Table 36-10-0639-01, household credit liabilities, December, millions of dollars")
        add_sheet(writer, "Sourced_Aggregates", load("sourced_aggregates.csv"),
                  "Published aggregate figures, each row carries its full source")
        add_sheet(writer, "SIM_Group_Profiles", load("sim_group_profiles.csv"),
                  "SIMULATION ONLY: profile of the 20,000 simulated applicants by group")
        add_sheet(writer, "SIM_Results_by_Group", load("sim_results_by_group.csv"),
                  "SIMULATION ONLY: test set results by model and group, with bootstrap 95 percent ranges and gap p-values")
        add_sheet(writer, "SIM_Coefficients_Trad", load("sim_traditional_logit_coefficients.csv"),
                  "SIMULATION ONLY: traditional model logistic regression fitted on training data (statsmodels), standardised features")
        add_sheet(writer, "SIM_RF_Importance", load("sim_rf_permutation_importance.csv"),
                  "SIMULATION ONLY: random forest permutation importance, traditional features, test set")
        add_sheet(writer, "SIM_Robustness_Seeds", load("sim_robustness_seeds.csv"),
                  "SIMULATION ONLY: headline approval gaps under four random seeds")
        add_sheet(writer, "SIM_Sensitivity", load("sim_sensitivity.csv"),
                  "SIMULATION ONLY: sensitivity to gig income variation and to the cutoff target")
        simdf = load("simulated_applicants.csv")
        add_sheet(writer, "SIM_Applicants_Sample", simdf.head(2000),
                  "SIMULATION ONLY: first 2,000 of 20,000 simulated applicants (full file: data/clean/simulated_applicants.csv)")
    print("Workbook written:", OUT)
    import openpyxl
    wb = openpyxl.load_workbook(OUT)
    print("Sheets:", wb.sheetnames)

if __name__ == "__main__":
    main()
