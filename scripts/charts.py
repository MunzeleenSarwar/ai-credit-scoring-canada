"""Part C: charts. Colour is used in charts only. All simulation charts carry
the word SIMULATION in the title. Reads only cleaned outputs."""
import json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLEAN = os.path.join(ROOT, "data", "clean")
FIG = os.path.join(ROOT, "figures")
os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})
C = {"cb": "#1f4e79", "recent": "#c00000", "mid": "#e69f00", "est": "#2e7d32",
     "gig": "#6a3d9a", "rgig": "#d7301f", "grey": "#666666"}
GROUPS = ["Canadian-born salaried", "Established immigrant salaried",
          "Recent immigrant salaried", "Gig / self-employed", "Recent immigrant gig"]
GLAB = ["Canadian-born\nsalaried", "Established\nimmigrant", "Recent\nimmigrant",
        "Gig /\nself-employed", "Recent immigrant\ngig"]
GCOL = [C["cb"], C["est"], C["recent"], C["gig"], C["rgig"]]

def save(fig, name):
    fig.tight_layout(); fig.savefig(os.path.join(FIG, name), dpi=200); plt.close(fig)
    print("chart:", name)

# 1. Employment and unemployment gaps by landing period
gaps = pd.read_csv(os.path.join(CLEAN, "lfs_immigrant_gaps.csv"))
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
for ax, kind, title in [(axes[0], "Employment gap", "Employment rate gap vs Canadian-born (pp)"),
                        (axes[1], "Unemployment gap", "Unemployment rate gap vs Canadian-born (pp)")]:
    for g, col, cc in [("Landed 5 years or less", "recent", C["recent"]),
                       ("Landed 5 to 10 years", "mid", C["mid"]),
                       ("Landed more than 10 years", "est", C["est"])]:
        ax.plot(gaps.Year, gaps[f"{kind}, {g} (pp)"], marker="o", ms=3, color=cc, label=g)
    ax.axhline(0, color="black", lw=0.8); ax.set_title(title); ax.set_xlabel("Year"); ax.legend(fontsize=8)
save(fig, "fig01_immigrant_gaps_over_time.png")

# 2. IMDB median wage trajectory, 1997 cohort
agg = pd.read_csv(os.path.join(CLEAN, "sourced_aggregates.csv"))
tr = agg[(agg.Dataset.str.startswith("Immigrant wage")) & (agg.Item.str.contains("by years since admission"))]
fig, ax = plt.subplots(figsize=(8, 4.4))
for g, cc in [("Economic immigrants", C["cb"]), ("Family sponsored immigrants", C["mid"]), ("Refugees", C["recent"])]:
    d = tr[tr.Group == g].copy(); d["y"] = d.Period.str.replace("Year ", "").astype(int)
    ax.plot(d.y, d.Value, marker="o", ms=3, color=cc, label=g)
ax.set_title("Median wage by years since admission, immigrants admitted in 1997\n(2018 dollars, Longitudinal Immigration Database)")
ax.set_xlabel("Years since admission"); ax.set_ylabel("Median wage ($)"); ax.legend()
save(fig, "fig02_wage_trajectory_imdb.png")

# 3. Non-standard work shares
ns = pd.read_csv(os.path.join(CLEAN, "nonstandard_shares.csv"))
fig, ax = plt.subplots(figsize=(8, 4.4))
ax.plot(ns.Year, ns["Temporary share of employees (%)"], color=C["recent"], marker="o", ms=3, label="Temporary share of employees")
ax.plot(ns.Year, ns["Self-employed share of employment (%)"], color=C["cb"], marker="s", ms=3, label="Self-employed share of employment")
ax.plot(ns.Year, ns["Part-time share of employment (%)"], color=C["mid"], marker="^", ms=3, label="Part-time share of employment")
ax.set_title("Non-standard work shares, Canada, 1997 to 2025 (%)")
ax.set_xlabel("Year"); ax.set_ylabel("Percent"); ax.legend()
save(fig, "fig03_nonstandard_shares.png")

# 4. Wealth gap
w = agg[agg.Dataset.str.startswith("Wealth")]
fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
for ax, age, groups in [(axes[0], "25 to 44", ["Recent immigrant families (0 to 9 years)", "Canadian-born families"]),
                        (axes[1], "35 to 64", ["Established immigrant families (10 years or more)", "Canadian-born families"])]:
    d = w[w.Item.str.contains(age)]
    x = np.arange(3); width = 0.36
    for i, g in enumerate(groups):
        vals = [float(d[(d.Group == g) & (d.Period == str(y))].Value.iloc[0]) / 1000 for y in [2016, 2019, 2023]]
        ax.bar(x + (i - 0.5) * width, vals, width, label=g.split(" (")[0],
               color=C["recent"] if "immigrant" in g else C["cb"])
    ax.set_xticks(x); ax.set_xticklabels(["2016", "2019", "2023"])
    ax.set_title(f"Major income earner age {age}"); ax.legend(fontsize=8)
axes[0].set_ylabel("Median net worth ($ thousands, 2023 dollars)")
fig.suptitle("Median net worth by immigrant status, Survey of Financial Security")
save(fig, "fig04_wealth_gap.png")

# 5. Core housing need with published confidence intervals
hou = pd.read_csv(os.path.join(CLEAN, "core_housing_need.csv"))
order = ["Non-immigrants", "Immigrants, more than 10 years in Canada",
         "Immigrants, more than 5 years to 10 years in Canada",
         "Immigrants, 5 years or less in Canada", "Non-permanent residents",
         "Immigrants"]
lab = ["Non-immigrants", "Immigrants, over 10 years", "Immigrants, 5 to 10 years",
       "Immigrants, 5 years or less", "Non-permanent residents", "All immigrants"]
fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharex=True)
for ax, yr in [(axes[0], 2021), (axes[1], 2022)]:
    d = hou[hou.Year == yr].set_index("Group").loc[order]
    yerr = np.array([d["In core housing need (%)"] - d["CI low (%)"],
                     d["CI high (%)"] - d["In core housing need (%)"]])
    ax.barh(lab, d["In core housing need (%)"], xerr=yerr, color=C["cb"], alpha=0.85,
            error_kw={"ecolor": "black", "capsize": 3})
    ax.set_title(f"{yr} (whiskers: published 95% range)"); ax.set_xlabel("Persons in core housing need (%)")
fig.suptitle("Core housing need by immigrant status, Canada excluding territories")
save(fig, "fig05_core_housing_need.png")

# 6. Equifax delinquency by age, Q4 2025
eq = agg[(agg.Dataset == "Equifax Market Pulse") & (agg.Item.str.contains("delinquency rate")) & (agg.Group.str.startswith("Age"))]
fig, ax = plt.subplots(figsize=(8, 4.4))
ax.bar([g.replace("Age ", "") for g in eq.Group], eq.Value, color=C["recent"], alpha=0.85)
ax.axhline(1.73, color="black", ls="--", lw=1, label="Canada, all ages: 1.73%")
ax.set_title("Equifax Canada: 90+ day non-mortgage delinquency rate by age, Q4 2025 (%)\nPublished aggregates, not microdata")
ax.set_ylabel("Percent"); ax.legend()
save(fig, "fig06_equifax_delinquency_by_age.png")

# 7 and 8. Simulation approval and false rejection
sim = pd.read_csv(os.path.join(CLEAN, "sim_results_by_group.csv"))
for metric, name, title in [("approval_rate", "fig07_sim_approval_rates.png", "SIMULATION: approval rate by group and model (test set)"),
                            ("false_rejection_rate_creditworthy", "fig08_sim_false_rejection.png", "SIMULATION: false rejection rate among creditworthy applicants (test set)")]:
    fig, ax = plt.subplots(figsize=(10, 4.6))
    x = np.arange(len(GROUPS)); width = 0.26
    for i, (model, cc) in enumerate([("Traditional", C["recent"]), ("No postal code", C["mid"]), ("Alternative data", C["est"])]):
        d = sim[sim.model == model].set_index("group").loc[GROUPS]
        ax.bar(x + (i - 1) * width, 100 * d[metric], width, label=model, color=cc)
    ax.set_xticks(x); ax.set_xticklabels(GLAB, fontsize=8.5)
    ax.set_title(title); ax.set_ylabel("Percent"); ax.legend()
    save(fig, name)

# 9. Traditional model coefficients (statsmodels logit, standardised features)
coef = pd.read_csv(os.path.join(CLEAN, "sim_traditional_logit_coefficients.csv"))
coef = coef[coef.feature != "const"].sort_values("coef")
fig, ax = plt.subplots(figsize=(8, 4.4))
cols = [C["recent"] if v > 0 else C["est"] for v in coef.coef]
ax.barh(coef.feature, coef.coef, xerr=1.96 * coef.std_err, color=cols,
        error_kw={"ecolor": "black", "capsize": 3})
ax.axvline(0, color="black", lw=0.8)
ax.set_title("SIMULATION: traditional model, effect on the log odds of not repaying\n(logistic regression on training data, standardised features, whiskers: 95% range)")
ax.set_xlabel("Coefficient (positive means higher predicted risk)")
save(fig, "fig09_sim_traditional_coefficients.png")

# 10. Random forest permutation importance
perm = pd.read_csv(os.path.join(CLEAN, "sim_rf_permutation_importance.csv")).sort_values("importance_mean")
fig, ax = plt.subplots(figsize=(8, 4.2))
ax.barh(perm.feature, perm.importance_mean, xerr=perm.importance_sd, color=C["gig"],
        error_kw={"ecolor": "black", "capsize": 3})
ax.set_title("SIMULATION: random forest, traditional features, importance by permutation\n(drop in AUC when a feature is shuffled, test set)")
ax.set_xlabel("Mean drop in AUC")
save(fig, "fig10_sim_rf_importance.png")

# 11. Mortgage debt, under 35 homeowners
md = agg[(agg.Dataset == "Homeownership trajectories") & (agg.Item.str.contains("outstanding mortgage debt"))]
fig, ax = plt.subplots(figsize=(8, 4.4))
for g, cc in [("Recent immigrant households", C["recent"]), ("Canadian-born households", C["cb"])]:
    d = md[md.Group == g]
    ax.plot(d.Period.astype(int), d.Value / 1000, marker="o", color=cc, label=g)
ax.set_title("Average outstanding mortgage debt, homeowner households headed by a person under 35\n(Survey of Financial Security and Canadian Housing Survey, via Statistics Canada 2026b)")
ax.set_ylabel("$ thousands"); ax.set_xlabel("Year"); ax.legend()
save(fig, "fig11_mortgage_debt_under35.png")
print("All charts done")
