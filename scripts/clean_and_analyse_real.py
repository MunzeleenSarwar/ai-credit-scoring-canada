"""Part A: clean the downloaded Statistics Canada tables, compute descriptive
gaps, and fit grouped-data models (weighted least squares with statsmodels).

Every headline number used in the report is printed at the end and saved to
data/clean/headline_numbers.json so each figure can be traced to this output.
Download date: 30 October 2026. Analysis language: Python.
"""
import json, os
import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(ROOT, "data")
CLEAN = os.path.join(DATA, "clean")
os.makedirs(CLEAN, exist_ok=True)
H = {}  # headline numbers

def read_filtered(table, usecols, filters, chunksize=400000):
    path = os.path.join(DATA, table, f"{table}.csv")
    parts = []
    for ch in pd.read_csv(path, usecols=usecols, chunksize=chunksize,
                          dtype=str, encoding="utf-8-sig"):
        m = pd.Series(True, index=ch.index)
        for col, allowed in filters.items():
            m &= ch[col].isin(allowed)
        if m.any():
            parts.append(ch[m])
    df = pd.concat(parts, ignore_index=True)
    df["VALUE"] = pd.to_numeric(df["VALUE"], errors="coerce")
    return df

STATUS = ["Born in Canada",
          "Immigrants, landed 5 or less years earlier",
          "Immigrants, landed more than 5 to 10 years earlier",
          "Immigrants, landed more than 10 years earlier"]
SHORT = {"Born in Canada": "Canadian-born",
         "Immigrants, landed 5 or less years earlier": "Landed 5 years or less",
         "Immigrants, landed more than 5 to 10 years earlier": "Landed 5 to 10 years",
         "Immigrants, landed more than 10 years earlier": "Landed more than 10 years"}

# ---------------------------------------------------------------- LFS immigrants
cols = ["REF_DATE", "GEO", "Immigrant status", "Country of birth",
        "Labour force characteristics", "Gender", "Age group", "Statistics", "VALUE"]
filt = {"Country of birth": ["Total - Country of birth"],
        "Age group": ["25 to 54 years"], "Statistics": ["Estimate"],
        "Immigrant status": STATUS,
        "Labour force characteristics": ["Population", "Labour force", "Employment",
            "Full-time employment", "Part-time employment",
            "Employment rate", "Unemployment rate", "Participation rate"]}
raw = read_filtered("14100472", cols, filt)
raw_rows = len(raw)
nat = raw[(raw.GEO == "Canada") & (raw.Gender == "Total - Gender")].copy()
wide = nat.pivot_table(index=["REF_DATE", "Immigrant status"],
                       columns="Labour force characteristics",
                       values="VALUE", aggfunc="first").reset_index()
wide.columns.name = None
wide = wide.rename(columns={"REF_DATE": "Year"})
wide["Part-time share of employment (%)"] = 100 * wide["Part-time employment"] / wide["Employment"]
wide["Group"] = wide["Immigrant status"].map(SHORT)
wide.to_csv(os.path.join(CLEAN, "lfs_immigrant_canada_25_54.csv"), index=False)

piv_emp = wide.pivot(index="Year", columns="Group", values="Employment rate")
piv_un = wide.pivot(index="Year", columns="Group", values="Unemployment rate")
gaps = pd.DataFrame({"Year": piv_emp.index.astype(int)})
for g in ["Landed 5 years or less", "Landed 5 to 10 years", "Landed more than 10 years"]:
    gaps[f"Employment gap, {g} (pp)"] = (piv_emp[g] - piv_emp["Canadian-born"]).values
    gaps[f"Unemployment gap, {g} (pp)"] = (piv_un[g] - piv_un["Canadian-born"]).values
gaps.to_csv(os.path.join(CLEAN, "lfs_immigrant_gaps.csv"), index=False)

def yr(df, y, group, col):
    return float(df[(df.Year.astype(int) == y) & (df.Group == group)][col].iloc[0])

H["lfs"] = {
    "age_group": "25 to 54 years", "gender": "Total - Gender", "geography": "Canada",
    "years": [int(wide.Year.min()), int(wide.Year.max())],
    "emp_rate_2025": {g: round(yr(wide, 2025, g, "Employment rate"), 1) for g in SHORT.values()},
    "unemp_rate_2025": {g: round(yr(wide, 2025, g, "Unemployment rate"), 1) for g in SHORT.values()},
    "emp_gap_recent_pp_2025": round(yr(wide, 2025, "Landed 5 years or less", "Employment rate") - yr(wide, 2025, "Canadian-born", "Employment rate"), 1),
    "unemp_gap_recent_pp_2025": round(yr(wide, 2025, "Landed 5 years or less", "Unemployment rate") - yr(wide, 2025, "Canadian-born", "Unemployment rate"), 1),
    "emp_gap_recent_pp_2015": round(yr(wide, 2015, "Landed 5 years or less", "Employment rate") - yr(wide, 2015, "Canadian-born", "Employment rate"), 1),
    "unemp_gap_recent_pp_2015": round(yr(wide, 2015, "Landed 5 years or less", "Unemployment rate") - yr(wide, 2015, "Canadian-born", "Unemployment rate"), 1),
    "emp_gap_recent_pp_2019": round(yr(wide, 2019, "Landed 5 years or less", "Employment rate") - yr(wide, 2019, "Canadian-born", "Employment rate"), 1),
    "unemp_gap_recent_pp_2019": round(yr(wide, 2019, "Landed 5 years or less", "Unemployment rate") - yr(wide, 2019, "Canadian-born", "Unemployment rate"), 1),
    "emp_gap_5to10_pp_2025": round(yr(wide, 2025, "Landed 5 to 10 years", "Employment rate") - yr(wide, 2025, "Canadian-born", "Employment rate"), 1),
    "emp_gap_over10_pp_2025": round(yr(wide, 2025, "Landed more than 10 years", "Employment rate") - yr(wide, 2025, "Canadian-born", "Employment rate"), 1),
    "parttime_share_2025": {g: round(yr(wide, 2025, g, "Part-time share of employment (%)"), 1) for g in SHORT.values()},
}
_recent_emp = yr(wide, 2025, "Landed 5 years or less", "Employment rate")
_cb_emp = yr(wide, 2025, "Canadian-born", "Employment rate")
H["lfs"]["emp_gap_recent_pct_2025"] = round(100 * (_recent_emp - _cb_emp) / _cb_emp, 1)

# --------------------------------------- Grouped OLS (WLS) for the immigrant gap
REGIONS = ["Atlantic region", "Quebec", "Ontario", "Manitoba and Saskatchewan",
           "Alberta", "British Columbia"]
cells = raw[(raw.GEO.isin(REGIONS)) & (raw.Gender.isin(["Men+", "Women+"]))].copy()
cellw = cells.pivot_table(index=["REF_DATE", "GEO", "Gender", "Immigrant status"],
                          columns="Labour force characteristics",
                          values="VALUE", aggfunc="first").reset_index()
cellw.columns.name = None
cellw.to_csv(os.path.join(CLEAN, "lfs_regression_cells.csv"), index=False)

def fit_gap_model(outcome, min_year=None, suffix=""):
    d = cellw.dropna(subset=[outcome, "Population"]).copy()
    if min_year:
        d = d[d["REF_DATE"].astype(int) >= min_year]
    d["status"] = pd.Categorical(d["Immigrant status"], categories=STATUS)
    X = pd.get_dummies(d[["status"]], drop_first=True, dtype=float)
    X.columns = ["landed_5_or_less", "landed_5_to_10", "landed_over_10"]
    X["year"] = d["REF_DATE"].astype(int)
    X = pd.concat([X.reset_index(drop=True),
                   pd.get_dummies(d["Gender"], prefix="sex", drop_first=True, dtype=float).reset_index(drop=True),
                   pd.get_dummies(d["GEO"], prefix="region", drop_first=True, dtype=float).reset_index(drop=True)], axis=1)
    X = sm.add_constant(X)
    y = d[outcome].astype(float).reset_index(drop=True)
    w = d["Population"].astype(float).reset_index(drop=True)
    res = sm.WLS(y, X, weights=w).fit(cov_type="HC1")
    tab = pd.DataFrame({"term": res.params.index, "coef": res.params.values,
                        "std_err": res.bse.values, "p_value": res.pvalues.values,
                        "ci_low": res.conf_int()[0].values, "ci_high": res.conf_int()[1].values})
    tab.to_csv(os.path.join(CLEAN, f"model_lfs_{outcome.replace(' ', '_').lower()}{suffix}.csv"), index=False)
    return res, tab, len(d)

model_tables = {}
for outcome in ["Employment rate", "Unemployment rate"]:
    res, tab, n = fit_gap_model(outcome)
    key = "employment" if outcome.startswith("Employment") else "unemployment"
    co = {r.term: r for r in tab.itertuples()}
    model_tables[key] = {
        "n_cells": n, "r_squared": round(float(res.rsquared), 3),
        "landed_5_or_less_coef": round(float(co["landed_5_or_less"].coef), 2),
        "landed_5_or_less_se": round(float(co["landed_5_or_less"].std_err), 2),
        "landed_5_or_less_p": float(co["landed_5_or_less"].p_value),
        "landed_5_or_less_ci": [round(float(co["landed_5_or_less"].ci_low), 2), round(float(co["landed_5_or_less"].ci_high), 2)],
        "landed_5_to_10_coef": round(float(co["landed_5_to_10"].coef), 2),
        "landed_5_to_10_p": float(co["landed_5_to_10"].p_value),
        "landed_over_10_coef": round(float(co["landed_over_10"].coef), 2),
        "landed_over_10_p": float(co["landed_over_10"].p_value),
        "year_coef": round(float(co["year"].coef), 3),
    }
H["lfs_models"] = model_tables
recent_tables = {}
for outcome in ["Employment rate", "Unemployment rate"]:
    res, tab, n = fit_gap_model(outcome, min_year=2019, suffix="_2019_2025")
    key = "employment" if outcome.startswith("Employment") else "unemployment"
    co = {r.term: r for r in tab.itertuples()}
    recent_tables[key] = {
        "n_cells": n, "r_squared": round(float(res.rsquared), 3),
        "landed_5_or_less_coef": round(float(co["landed_5_or_less"].coef), 2),
        "landed_5_or_less_se": round(float(co["landed_5_or_less"].std_err), 2),
        "landed_5_or_less_ci": [round(float(co["landed_5_or_less"].ci_low), 2), round(float(co["landed_5_or_less"].ci_high), 2)],
        "landed_5_to_10_coef": round(float(co["landed_5_to_10"].coef), 2),
        "landed_over_10_coef": round(float(co["landed_over_10"].coef), 2),
    }
H["lfs_models_2019_2025"] = recent_tables

# ------------------------------------------------------- Non-standard work shares
cols2 = ["REF_DATE", "GEO", "Job permanency",
         "North American Industry Classification System (NAICS)", "Gender", "Age group", "VALUE"]
f2 = {"GEO": ["Canada"], "Gender": ["Total - Gender", "Men+", "Women+"],
      "Age group": ["15 years and over"],
      "North American Industry Classification System (NAICS)": ["Total employees, all industries"],
      "Job permanency": ["Permanent employees", "Temporary employees",
                          "Total employees, permanent and temporary",
                          "Term or contract job", "Seasonal job", "Casual job"]}
perm = read_filtered("14100072", cols2, f2)
perm_nat = perm[perm.Gender == "Total - Gender"].pivot_table(
    index="REF_DATE", columns="Job permanency", values="VALUE", aggfunc="first")
perm_nat["Temporary share of employees (%)"] = 100 * perm_nat["Temporary employees"] / perm_nat["Total employees, permanent and temporary"]
perm_nat = perm_nat.reset_index().rename(columns={"REF_DATE": "Year"})
perm_nat.to_csv(os.path.join(CLEAN, "job_permanency_canada.csv"), index=False)

cols3 = ["REF_DATE", "GEO", "Class of worker",
         "North American Industry Classification System (NAICS)", "Gender", "VALUE"]
f3 = {"GEO": ["Canada"], "Gender": ["Total - Gender"],
      "North American Industry Classification System (NAICS)": ["Total employees, all industries"],
      "Class of worker": ["Self-employed", "Total employed, all classes of workers", "Employees"]}
f3["North American Industry Classification System (NAICS)"] = ["Total employed, all industries"]
cls = read_filtered("14100027", cols3, f3)
cls_nat = cls.pivot_table(index="REF_DATE", columns="Class of worker", values="VALUE", aggfunc="first")
cls_nat["Self-employed share of employment (%)"] = 100 * cls_nat["Self-employed"] / cls_nat["Total employed, all classes of workers"]
cls_nat = cls_nat.reset_index().rename(columns={"REF_DATE": "Year"})
cls_nat.to_csv(os.path.join(CLEAN, "class_of_worker_canada.csv"), index=False)

cols4 = ["REF_DATE", "GEO", "Labour force characteristics", "Gender", "Age group", "VALUE"]
f4 = {"GEO": ["Canada"], "Gender": ["Total - Gender"], "Age group": ["15 years and over"],
      "Labour force characteristics": ["Employment", "Full-time employment", "Part-time employment"]}
pt = read_filtered("14100327", cols4, f4)
pt_nat = pt.pivot_table(index="REF_DATE", columns="Labour force characteristics", values="VALUE", aggfunc="first")
pt_nat["Part-time share of employment (%)"] = 100 * pt_nat["Part-time employment"] / pt_nat["Employment"]
pt_nat = pt_nat.reset_index().rename(columns={"REF_DATE": "Year"})
pt_nat.to_csv(os.path.join(CLEAN, "parttime_share_canada.csv"), index=False)

ns = perm_nat[["Year", "Temporary share of employees (%)"]].merge(
     cls_nat[["Year", "Self-employed share of employment (%)"]], on="Year").merge(
     pt_nat[["Year", "Part-time share of employment (%)"]], on="Year")
ns["Year"] = ns["Year"].astype(int)
ns = ns[ns.Year >= 1997]
ns.to_csv(os.path.join(CLEAN, "nonstandard_shares.csv"), index=False)

def trend(series_name, df, col, start=1997):
    d = df[df.Year >= start].dropna(subset=[col])
    X = sm.add_constant(d["Year"].astype(float))
    r = sm.OLS(d[col].astype(float), X).fit(cov_type="HC1")
    return {"slope_per_year": round(float(r.params.iloc[1]), 3),
            "slope_per_10_years_pp": round(10 * float(r.params.iloc[1]), 2),
            "p_value": float(r.pvalues.iloc[1]), "r_squared": round(float(r.rsquared), 3),
            "value_first": round(float(d[col].iloc[0]), 1), "year_first": int(d.Year.iloc[0]),
            "value_last": round(float(d[col].iloc[-1]), 1), "year_last": int(d.Year.iloc[-1])}

H["nonstandard"] = {
    "temporary": trend("temporary", ns, "Temporary share of employees (%)"),
    "self_employed": trend("self", ns, "Self-employed share of employment (%)"),
    "part_time": trend("pt", ns, "Part-time share of employment (%)"),
    "temporary_2025_breakdown": {
        "term_or_contract": round(float(perm_nat[perm_nat.Year.astype(int) == 2025]["Term or contract job"].iloc[0]), 0),
        "seasonal": round(float(perm_nat[perm_nat.Year.astype(int) == 2025]["Seasonal job"].iloc[0]), 0),
        "casual": round(float(perm_nat[perm_nat.Year.astype(int) == 2025]["Casual job"].iloc[0]), 0),
        "temporary_total": round(float(perm_nat[perm_nat.Year.astype(int) == 2025]["Temporary employees"].iloc[0]), 0),
        "employees_total": round(float(perm_nat[perm_nat.Year.astype(int) == 2025]["Total employees, permanent and temporary"].iloc[0]), 0),
    },
}
# Temporary share by sex, trend model with interaction
perm_sex = perm[perm.Gender.isin(["Men+", "Women+"])].pivot_table(
    index=["REF_DATE", "Gender"], columns="Job permanency", values="VALUE", aggfunc="first").reset_index()
perm_sex["temp_share"] = 100 * perm_sex["Temporary employees"] / perm_sex["Total employees, permanent and temporary"]
perm_sex["year"] = perm_sex["REF_DATE"].astype(int)
perm_sex["female"] = (perm_sex.Gender == "Women+").astype(int)
perm_sex["year_c"] = perm_sex.year - 2011
X = sm.add_constant(pd.DataFrame({"year_c": perm_sex.year_c, "female": perm_sex.female,
                                  "year_x_female": perm_sex.year_c * perm_sex.female}))
rsex = sm.OLS(perm_sex.temp_share, X).fit(cov_type="HC1")
sex_tab = pd.DataFrame({"term": rsex.params.index, "coef": rsex.params.values,
                        "std_err": rsex.bse.values, "p_value": rsex.pvalues.values})
sex_tab.to_csv(os.path.join(CLEAN, "model_temp_share_by_sex.csv"), index=False)
H["nonstandard"]["temp_share_by_sex_model"] = {
    "female_level_pp_at_2011": round(float(rsex.params["female"]), 2),
    "year_x_female_p": float(rsex.pvalues["year_x_female"]),
    "r_squared": round(float(rsex.rsquared), 3),
    "temp_share_men_2025": round(float(perm_sex[(perm_sex.year == 2025) & (perm_sex.female == 0)].temp_share.iloc[0]), 1),
    "temp_share_women_2025": round(float(perm_sex[(perm_sex.year == 2025) & (perm_sex.female == 1)].temp_share.iloc[0]), 1),
}

# ---------------------------------------------------------------- Core housing need
GROUPS_H = ["Non-immigrants", "Immigrants", "Immigrants, 5 years or less in Canada",
            "Immigrants, more than 5 years to 10 years in Canada",
            "Immigrants, more than 10 years in Canada", "Non-permanent residents"]
cols5 = ["REF_DATE", "GEO", "Tenure", "Sociodemographic characteristics",
         "Core housing need", "Statistics", "VALUE"]
f5 = {"GEO": ["Canada (excluding territories)"], "Tenure": ["Total, by tenure"],
      "Core housing need": ["In core housing need"],
      "Sociodemographic characteristics": GROUPS_H,
      "Statistics": ["Percentage of persons", "Number of persons",
                     "Lower bound of 95% confidence interval, percentage of persons",
                     "Upper bound of 95% confidence interval, percentage of persons"]}
hou = read_filtered("46100074", cols5, f5)
hou_p = hou.pivot_table(index=["REF_DATE", "Sociodemographic characteristics"],
                        columns="Statistics", values="VALUE", aggfunc="first").reset_index()
hou_p.columns.name = None
hou_p = hou_p.rename(columns={"REF_DATE": "Year",
    "Sociodemographic characteristics": "Group",
    "Percentage of persons": "In core housing need (%)",
    "Number of persons": "Persons in core housing need",
    "Lower bound of 95% confidence interval, percentage of persons": "CI low (%)",
    "Upper bound of 95% confidence interval, percentage of persons": "CI high (%)"})
hou_p.to_csv(os.path.join(CLEAN, "core_housing_need.csv"), index=False)

def hou_val(year, group, col="In core housing need (%)"):
    s = hou_p[(hou_p.Year.astype(int) == year) & (hou_p.Group == group)][col]
    return round(float(s.iloc[0]), 1) if len(s) else None

H["housing"] = {"years_available": sorted(hou_p.Year.astype(int).unique().tolist()),
    "rate_2022": {g: hou_val(2022, g) for g in GROUPS_H},
    "ci_2022": {g: [hou_val(2022, g, "CI low (%)"), hou_val(2022, g, "CI high (%)")] for g in GROUPS_H},
    "rate_2021": {g: hou_val(2021, g) for g in GROUPS_H},
    "rate_2018": {g: hou_val(2018, g) for g in GROUPS_H}}
# Weighted linear probability model on group-year rates (population counts as
# weights). Counts are population estimates, not sample sizes, so p-values are
# NOT survey design based; the model is used for adjusted magnitudes only.
tot = read_filtered("46100074", cols5,
    {"GEO": ["Canada (excluding territories)"], "Tenure": ["Total, by tenure"],
     "Core housing need": ["In core housing need", "Not in core housing need"],
     "Sociodemographic characteristics": GROUPS_H, "Statistics": ["Number of persons"]})
totp = tot.pivot_table(index=["REF_DATE", "Sociodemographic characteristics", "Core housing need"],
                       values="VALUE", aggfunc="first").reset_index()
lp = hou_p.merge(totp[totp["Core housing need"] == "Not in core housing need"][["REF_DATE", "Sociodemographic characteristics", "VALUE"]],
                 left_on=["Year", "Group"], right_on=["REF_DATE", "Sociodemographic characteristics"], how="left")
lp["total_persons"] = lp["Persons in core housing need"] + lp["VALUE"]
lp = lp.dropna(subset=["total_persons"])
lp["rate"] = lp["In core housing need (%)"] / 100.0
lp["grp"] = pd.Categorical(lp.Group, categories=["Non-immigrants"] + GROUPS_H[1:])
Xl = pd.get_dummies(lp[["grp"]], drop_first=True, dtype=float)
Xl.columns = [c.replace("grp_", "g_").replace(" ", "_").replace(",", "") for c in Xl.columns]
Xl["year"] = lp.Year.astype(int).values
Xl = sm.add_constant(Xl)
lpm = sm.WLS(lp.rate, Xl, weights=lp.total_persons).fit(cov_type="HC1")
lpm_tab = pd.DataFrame({"term": lpm.params.index, "coef_pp": 100 * lpm.params.values,
                        "std_err_pp": 100 * lpm.bse.values, "p_value": lpm.pvalues.values})
lpm_tab.to_csv(os.path.join(CLEAN, "model_core_housing_lpm.csv"), index=False)
H["housing"]["lpm_recent_coef_pp"] = round(100 * float(lpm.params[[c for c in lpm.params.index if "5_years_or_less" in c][0]]), 1)
H["housing"]["lpm_npr_coef_pp"] = round(100 * float(lpm.params[[c for c in lpm.params.index if "Non-permanent" in c][0]]), 1)
H["housing"]["lpm_r_squared"] = round(float(lpm.rsquared), 3)

# Renter vs owner split for recent immigrants and non-immigrants, latest year
f5b = dict(f5); f5b["Tenure"] = ["Owner household", "Renter household"]
f5b["Sociodemographic characteristics"] = ["Immigrants, 5 years or less in Canada", "Non-immigrants"]
f5b["Statistics"] = ["Percentage of persons"]
hou2 = read_filtered("46100074", cols5, f5b)
hou2 = hou2[["REF_DATE", "Tenure", "Sociodemographic characteristics", "VALUE"]]
hou2.to_csv(os.path.join(CLEAN, "core_housing_by_tenure.csv"), index=False)
def tenure_val(year, tenure, group):
    s = hou2[(hou2.REF_DATE.astype(int) == year) & (hou2.Tenure == tenure) &
             (hou2["Sociodemographic characteristics"] == group)].VALUE
    return round(float(s.iloc[0]), 1) if len(s) else None
H["housing"]["by_tenure_latest_year"] = {
    "year": int(hou2.REF_DATE.astype(int).max()),
    "recent_renter": tenure_val(int(hou2.REF_DATE.astype(int).max()), "Renter household", "Immigrants, 5 years or less in Canada"),
    "recent_owner": tenure_val(int(hou2.REF_DATE.astype(int).max()), "Owner household", "Immigrants, 5 years or less in Canada"),
    "nonimm_renter": tenure_val(int(hou2.REF_DATE.astype(int).max()), "Renter household", "Non-immigrants"),
    "nonimm_owner": tenure_val(int(hou2.REF_DATE.astype(int).max()), "Owner household", "Non-immigrants"),
}

# ------------------------------------------------------------- SFS general (no immigrant split in public table)
cols6 = ["REF_DATE", "GEO", "Assets and debts", "Age group", "Economic family type",
         "Statistics", "Confidence intervals", "UOM", "VALUE"]
f6 = {"GEO": ["Canada"], "Economic family type": ["Economic families and persons not in an economic family"],
      "Confidence intervals": ["Estimate"],
      "Assets and debts": ["Net worth (total assets less total debt)", "Total debt",
                           "Credit card and installment debt"],
      "Statistics": ["Median value for those holding asset or debt",
                     "Percentage holding asset or debt", "Average value for those holding asset or debt"]}
sfs = read_filtered("11100016", cols6, f6)
sfs = sfs[["REF_DATE", "Assets and debts", "Age group", "Statistics", "UOM", "VALUE"]]
sfs.to_csv(os.path.join(CLEAN, "sfs_general.csv"), index=False)
def sfs_val(year, asset, age, stat):
    s = sfs[(sfs.REF_DATE.astype(int) == year) & (sfs["Assets and debts"] == asset) &
            (sfs["Age group"] == age) & (sfs.Statistics == stat)].VALUE
    return float(s.iloc[0]) if len(s) else None
H["sfs_general"] = {
    "median_net_worth_all_ages": {y: sfs_val(y, "Net worth (total assets less total debt)", "All ages", "Median value for those holding asset or debt") for y in [2016, 2019, 2023]},
    "pct_holding_credit_card_debt": {y: sfs_val(y, "Credit card and installment debt", "All ages", "Percentage holding asset or debt") for y in [2016, 2019, 2023]},
    "median_credit_card_debt_holders": {y: sfs_val(y, "Credit card and installment debt", "All ages", "Median value for those holding asset or debt") for y in [2016, 2019, 2023]},
    "note": "Public SFS table 11-10-0016-01 has no immigrant status breakdown. Immigrant wealth figures come from the published StatCan study recorded in Sourced_Aggregates.",
}

# ------------------------------------------------------------- Household credit totals
cols7 = ["REF_DATE", "GEO", "Seasonality", "Credit liabilities of households", "VALUE"]
f7 = {"GEO": ["Canada"], "Seasonality": ["Seasonally adjusted data"],
      "Credit liabilities of households": ["Total credit liabilities of households",
                                           "Credit cards", "Residential mortgages"]}
cred = read_filtered("36100639", cols7, f7)
cred["REF_DATE"] = cred["REF_DATE"].astype(str)
dec = cred[cred.REF_DATE.str.endswith("-12")].copy()
dec["Year"] = dec.REF_DATE.str[:4].astype(int)
dec = dec[dec.Year >= 2015]
dec_p = dec.pivot_table(index="Year", columns="Credit liabilities of households", values="VALUE", aggfunc="first")
dec_p.to_csv(os.path.join(CLEAN, "household_credit_december.csv"))
latest = cred.sort_values("REF_DATE").groupby("Credit liabilities of households").tail(1)
H["household_credit"] = {
    "dec_2024_total_bn": round(float(dec_p.loc[2024, "Total credit liabilities of households"]) / 1000, 2) if 2024 in dec_p.index else None,
    "dec_2024_credit_cards_bn": round(float(dec_p.loc[2024, "Credit cards"]) / 1000, 1) if 2024 in dec_p.index else None,
    "latest": {r["Credit liabilities of households"]: {"date": r.REF_DATE, "value_mn": float(r.VALUE)} for _, r in latest.iterrows()},
}

with open(os.path.join(CLEAN, "headline_numbers.json"), "w") as fh:
    json.dump(H, fh, indent=1, default=str)
print(json.dumps(H, indent=1, default=str))
print("\nRaw filtered LFS immigrant rows:", raw_rows)
for f in sorted(os.listdir(CLEAN)):
    print("clean file:", f)
