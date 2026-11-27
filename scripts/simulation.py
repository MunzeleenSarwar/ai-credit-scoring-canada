"""Part B: SIMULATED credit scoring test. All results in this script are from
simulated applicants. No real bank data is used. The design is stated in full
in the report (Section 5) and in the assumptions table printed by this script.

Ground truth: the chance that an applicant does not repay depends only on
annual income, debt-to-income, a true expense burden, and a reliability term.
Monthly income variation, length of Canadian history, area score and number
of employers do NOT enter the ground truth formula.

Why fitted models still learn to use those features (the mechanism tested):
1. For salaried workers, monthly variation is generated from the same hidden
   instability factor that raises the expense burden, so variation predicts
   default in pooled training data. For gig workers, variation is structural
   (it comes from the job type) and is generated independently of that factor.
2. Reliability rises with TOTAL work experience (Canadian plus foreign).
   Canadian-only history understates the experience of immigrants, but matches
   total experience for the Canadian-born.
3. For most groups, area risk is linked to the expense burden through area
   averages. For recent immigrants, area is assigned by settlement patterns
   and is independent of the applicant's own expense burden.
A model fitted on pooled data learns average relationships and applies them
to everyone. The test measures the cost of that averaging by group.
"""
import json, os
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLEAN = os.path.join(ROOT, "data", "clean")
os.makedirs(CLEAN, exist_ok=True)
MAIN_SEED = 42
GROUPS = ["Canadian-born salaried", "Established immigrant salaried",
          "Recent immigrant salaried", "Gig / self-employed",
          "Recent immigrant gig"]
REF = "Canadian-born salaried"

def generate(seed=MAIN_SEED, gig_cv_mean=0.45, n_per_group=4000):
    rng = np.random.default_rng(seed)
    frames = []
    for g in GROUPS:
        n = n_per_group
        u = rng.normal(0, 1, n)                      # hidden instability factor
        eps = rng.normal(0, 1, n)
        # Income levels follow the real-data pattern: recent immigrants earn
        # less at landing, established immigrants are close to Canadian-born.
        med_income = {"Canadian-born salaried": 68000, "Established immigrant salaried": 66000,
                      "Recent immigrant salaried": 52000, "Gig / self-employed": 58000,
                      "Recent immigrant gig": 48000}[g]
        income = rng.lognormal(np.log(med_income), 0.45, n)
        dti = np.clip(rng.normal(0.34, 0.13, n), 0.03, 0.85)
        # Work history in months
        if g == "Canadian-born salaried":
            can_hist = rng.uniform(72, 300, n); foreign = np.zeros(n)
        elif g == "Established immigrant salaried":
            can_hist = rng.uniform(120, 280, n); foreign = rng.uniform(24, 120, n)
        elif g == "Recent immigrant salaried":
            can_hist = rng.uniform(6, 60, n); foreign = rng.uniform(36, 200, n)
        elif g == "Gig / self-employed":
            recent_like = rng.random(n) < 0.40
            can_hist = np.where(recent_like, rng.uniform(6, 60, n), rng.uniform(72, 300, n))
            foreign = np.where(recent_like, rng.uniform(24, 160, n), rng.uniform(0, 60, n))
        else:
            can_hist = rng.uniform(6, 60, n); foreign = rng.uniform(24, 160, n)
        total_work = can_hist + foreign
        # Monthly income variation (coefficient of variation)
        if "Gig" in g or "gig" in g:
            cv = np.clip(rng.normal(gig_cv_mean, 0.12, n), 0.10, 0.95)
            single_emp = (rng.random(n) < 0.10).astype(int)
        else:
            cv = 0.05 + 0.07 / (1 + np.exp(-u))       # rises with instability u
            single_emp = (rng.random(n) < 0.95).astype(int)
        # True expense burden: rises with u for everyone, same rule all groups
        expense = 1 / (1 + np.exp(-(0.55 * u + 0.45 * eps)))
        # Area risk score, 0 to 1, higher means the lender's historical area
        # index is worse. Settlement density differs by group.
        p_dense = {"Canadian-born salaried": 0.15, "Established immigrant salaried": 0.35,
                   "Recent immigrant salaried": 0.65, "Gig / self-employed": 0.35,
                   "Recent immigrant gig": 0.65}[g]
        dense = rng.random(n) < p_dense
        if g in ("Recent immigrant salaried", "Recent immigrant gig"):
            area = np.where(dense, rng.normal(0.72, 0.10, n), rng.normal(0.42, 0.10, n))
        else:
            area = np.clip(0.30 + 0.55 * expense + rng.normal(0, 0.08, n), 0, 1)
            area = np.where(dense, np.clip(area + 0.08, 0, 1), area)
        area = np.clip(area, 0, 1)
        # Reliability: rises with total work experience, same rule all groups
        tw_z = (total_work - 170) / 100.0
        reliability = 0.45 * tw_z + np.sqrt(1 - 0.45 ** 2) * rng.normal(0, 1, n)
        # Rent history: renters get months of on-time rent, linked to reliability
        p_rent = {"Canadian-born salaried": 0.45, "Established immigrant salaried": 0.35,
                  "Recent immigrant salaried": 0.85, "Gig / self-employed": 0.55,
                  "Recent immigrant gig": 0.85}[g]
        renter = rng.random(n) < p_rent
        rent_months = np.where(renter, np.clip(24 + 14 * reliability + rng.normal(0, 6, n), 0, 60), 0)
        # Ground truth default probability: capacity factors only
        z = (-2.55 - 0.028 * (income / 1000 - 55) + 3.4 * (dti - 0.34)
             + 2.3 * (expense - 0.5) - 0.55 * reliability)
        p_default = 1 / (1 + np.exp(-z))
        default = (rng.random(n) < p_default).astype(int)
        frames.append(pd.DataFrame({
            "group": g, "annual_income": income, "dti": dti,
            "canadian_history_months": can_hist, "total_work_months": total_work,
            "income_cv": cv, "single_employer": single_emp, "area_risk": area,
            "rent_months_on_time": rent_months, "expense_burden_true": expense,
            "reliability_true": reliability, "default": default}))
    return pd.concat(frames, ignore_index=True)

FEATURES = {
    "Traditional": ["canadian_history_months", "income_cv", "single_employer",
                    "annual_income", "dti", "area_risk"],
    "No postal code": ["canadian_history_months", "income_cv", "single_employer",
                       "annual_income", "dti"],
    "Alternative data": ["total_work_months", "annual_income", "dti",
                         "rent_months_on_time"],
}
PRETTY = {"canadian_history_months": "Months of Canadian credit history",
          "income_cv": "Monthly income variation",
          "single_employer": "Single employer (yes=1)",
          "annual_income": "Annual income", "dti": "Debt-to-income ratio",
          "area_risk": "Area risk score (postal code area)",
          "total_work_months": "Total work history, Canada plus abroad (months)",
          "rent_months_on_time": "Months of on-time rent payments"}

def cutoff_for_target(scores, target=0.80):
    """Pre-specified cutoff rule: on TRAINING data only, choose the score
    cutoff so that the approval rate for the reference group equals target."""
    return np.quantile(scores, 1 - target)

def group_metrics(df, approve, default_col="default"):
    out = {}
    for g, d in df.groupby("group"):
        a = approve[d.index.values] if isinstance(approve, pd.Series) else approve
        idx = d.index.values
        ap = approve.loc[idx] if isinstance(approve, pd.Series) else None
        good = d[default_col] == 0
        approved = ap.astype(bool)
        out[g] = {
            "n": int(len(d)),
            "approval_rate": float(approved.mean()),
            "false_rejection_rate_creditworthy": float(1 - approved[good].mean()) if good.any() else np.nan,
            "default_rate_among_approved": float(d.loc[approved, default_col].mean()) if approved.any() else np.nan,
            "true_default_rate": float(d[default_col].mean()),
        }
    return out

def run_pipeline(df, target=0.80):
    train, test = train_test_split(df, test_size=0.40, random_state=MAIN_SEED,
                                   stratify=df["group"])
    results, preds, models = {}, {}, {}
    for name, feats in FEATURES.items():
        sc = StandardScaler().fit(train[feats])
        lr = LogisticRegression(C=1.0, max_iter=1000)
        lr.fit(sc.transform(train[feats]), train["default"])
        ref_train = train[train.group == REF]
        ref_scores = lr.predict_proba(sc.transform(ref_train[feats]))[:, 0]
        cut = cutoff_for_target(ref_scores, target)   # approve if P(no default) >= cut
        p_no_default_test = lr.predict_proba(sc.transform(test[feats]))[:, 0]
        approve = pd.Series(p_no_default_test >= cut, index=test.index)
        m = group_metrics(test, approve)
        auc = roc_auc_score(test["default"], 1 - p_no_default_test)
        acc = accuracy_score(test["default"], (p_no_default_test < 0.5).astype(int))
        results[name] = {"metrics": m, "auc": float(auc), "accuracy": float(acc),
                         "cutoff_prob_no_default": float(cut)}
        preds[name] = {"approve": approve, "p_default": pd.Series(1 - p_no_default_test, index=test.index)}
        models[name] = (lr, sc, feats)
    return train, test, results, preds, models

def bootstrap_gaps(test, preds, n_boot=1000, seed=7):
    rng = np.random.default_rng(seed)
    ci = {}
    for name in FEATURES:
        ap = preds[name]["approve"]
        rows = {}
        groups_idx = {g: np.array(d.index) for g, d in test.groupby("group")}
        boot = {g: {"approval": [], "frr": []} for g in GROUPS}
        for b in range(n_boot):
            for g in GROUPS:
                idx = groups_idx[g]
                s = rng.choice(idx, size=len(idx), replace=True)
                d = test.loc[s]; a = ap.loc[s]
                boot[g]["approval"].append(float(a.mean()))
                good = d["default"] == 0
                boot[g]["frr"].append(float(1 - a[good.values].mean()))
        ref_a = np.array(boot[REF]["approval"]); ref_f = np.array(boot[REF]["frr"])
        for g in GROUPS:
            ga = np.array(boot[g]["approval"]); gf = np.array(boot[g]["frr"])
            rows[g] = {
                "approval_ci": [float(np.percentile(ga, 2.5)), float(np.percentile(ga, 97.5))],
                "frr_ci": [float(np.percentile(gf, 2.5)), float(np.percentile(gf, 97.5))],
                "approval_gap_pp_ci": [float(np.percentile(100 * (ga - ref_a), 2.5)), float(np.percentile(100 * (ga - ref_a), 97.5))],
                "frr_gap_pp_ci": [float(np.percentile(100 * (gf - ref_f), 2.5)), float(np.percentile(100 * (gf - ref_f), 97.5))],
            }
        ci[name] = rows
    return ci

def z_tests(test, preds):
    out = {}
    for name in FEATURES:
        ap = preds[name]["approve"]
        ref = test[test.group == REF]; ra = ap.loc[ref.index]
        rows = {}
        for g in GROUPS:
            d = test[test.group == g]; a = ap.loc[d.index]
            table = np.array([[a.sum(), (~a).sum()], [ra.sum(), (~ra).sum()]])
            chi2, p, _, _ = stats.chi2_contingency(table)
            rows[g] = {"chi2": float(chi2), "p_value": float(p),
                       "approval_gap_pp": float(100 * (a.mean() - ra.mean())),
                       "approval_ratio": float(a.mean() / ra.mean())}
        out[name] = rows
    return out

def main():
    df = generate()
    df.to_csv(os.path.join(CLEAN, "simulated_applicants.csv"), index=False)
    profiles = df.groupby("group").agg(
        n=("default", "size"), median_income=("annual_income", "median"),
        mean_dti=("dti", "mean"), mean_cv=("income_cv", "mean"),
        mean_canadian_history=("canadian_history_months", "mean"),
        mean_total_work=("total_work_months", "mean"),
        mean_area_risk=("area_risk", "mean"), mean_rent_months=("rent_months_on_time", "mean"),
        true_default_rate=("default", "mean")).reset_index()
    profiles.to_csv(os.path.join(CLEAN, "sim_group_profiles.csv"), index=False)

    train, test, results, preds, models = run_pipeline(df)
    ci = bootstrap_gaps(test, preds)
    zt = z_tests(test, preds)

    # statsmodels logistic for the traditional model, fitted on training data
    feats = FEATURES["Traditional"]
    sc = StandardScaler().fit(train[feats])
    Xtr = pd.DataFrame(sc.transform(train[feats]), columns=[PRETTY[f] for f in feats])
    logit = sm.Logit(train["default"].values, sm.add_constant(Xtr)).fit(disp=0)
    coef_tab = pd.DataFrame({"feature": logit.params.index, "coef": logit.params.values,
                             "std_err": logit.bse.values, "p_value": logit.pvalues.values,
                             "odds_ratio": np.exp(logit.params.values),
                             "ci_low": logit.conf_int()[0].values, "ci_high": logit.conf_int()[1].values})
    coef_tab.to_csv(os.path.join(CLEAN, "sim_traditional_logit_coefficients.csv"), index=False)

    # Tree models on the traditional feature set (Fuster et al. comparison)
    X_train_raw, X_test_raw = train[feats], test[feats]
    rf = RandomForestClassifier(n_estimators=300, random_state=MAIN_SEED, n_jobs=-1)
    rf.fit(X_train_raw, train["default"])
    gb = HistGradientBoostingClassifier(random_state=MAIN_SEED)
    gb.fit(X_train_raw, train["default"])
    tree_results = {}
    for label, mdl in [("Random forest", rf), ("Gradient boosting", gb)]:
        ref_scores = mdl.predict_proba(train[train.group == REF][feats])[:, 0]
        cut = cutoff_for_target(ref_scores, 0.80)
        p_nd = mdl.predict_proba(X_test_raw)[:, 0]
        approve = pd.Series(p_nd >= cut, index=test.index)
        m = group_metrics(test, approve)
        tree_results[label] = {"metrics": m,
                               "auc": float(roc_auc_score(test["default"], 1 - p_nd)),
                               "gap_gig_pp": float(100 * (m["Gig / self-employed"]["approval_rate"] - m[REF]["approval_rate"])),
                               "gap_recent_pp": float(100 * (m["Recent immigrant salaried"]["approval_rate"] - m[REF]["approval_rate"]))}
    perm = permutation_importance(rf, X_test_raw, test["default"], n_repeats=10,
                                  random_state=MAIN_SEED, scoring="roc_auc")
    perm_tab = pd.DataFrame({"feature": [PRETTY[f] for f in feats],
                             "importance_mean": perm.importances_mean,
                             "importance_sd": perm.importances_std}).sort_values("importance_mean", ascending=False)
    perm_tab.to_csv(os.path.join(CLEAN, "sim_rf_permutation_importance.csv"), index=False)

    # Calibration by group for traditional and alternative logistic models
    calib = {}
    for name in ["Traditional", "Alternative data"]:
        rows = {}
        for g, d in test.groupby("group"):
            rows[g] = {"mean_predicted_default": float(preds[name]["p_default"].loc[d.index].mean()),
                       "actual_default_rate": float(d["default"].mean())}
        calib[name] = rows

    # Matched comparison: same income band and debt band, traditional model
    band = test[(test.annual_income >= 50000) & (test.annual_income <= 70000) &
                (test.dti >= 0.25) & (test.dti <= 0.45)]
    matched = {}
    for name in FEATURES:
        ap = preds[name]["approve"]
        matched[name] = {g: float(ap.loc[d.index].mean()) for g, d in band.groupby("group")}
    matched_n = {g: int(len(d)) for g, d in band.groupby("group")}

    # Fairness summary rows for the workbook
    rows = []
    for name in FEATURES:
        refm = results[name]["metrics"][REF]
        for g in GROUPS:
            m = results[name]["metrics"][g]
            rows.append({"model": name, "group": g, **m,
                         "approval_diff_pp_vs_ref": 100 * (m["approval_rate"] - refm["approval_rate"]),
                         "approval_ratio_vs_ref": m["approval_rate"] / refm["approval_rate"],
                         "equal_opportunity_diff_pp": 100 * ((1 - m["false_rejection_rate_creditworthy"]) - (1 - refm["false_rejection_rate_creditworthy"])),
                         "approval_ci_low": ci[name][g]["approval_ci"][0],
                         "approval_ci_high": ci[name][g]["approval_ci"][1],
                         "frr_ci_low": ci[name][g]["frr_ci"][0],
                         "frr_ci_high": ci[name][g]["frr_ci"][1],
                         "gap_p_value": zt[name][g]["p_value"]})
    pd.DataFrame(rows).to_csv(os.path.join(CLEAN, "sim_results_by_group.csv"), index=False)

    # Robustness A: different seeds (logistic only)
    rob = []
    for s in [42, 123, 2024, 7]:
        d2 = generate(seed=s)
        _, t2, r2, _, _ = run_pipeline(d2)
        for name in ["Traditional", "Alternative data"]:
            rob.append({"seed": s, "model": name,
                        "gap_gig_pp": 100 * (r2[name]["metrics"]["Gig / self-employed"]["approval_rate"] - r2[name]["metrics"][REF]["approval_rate"]),
                        "gap_recent_pp": 100 * (r2[name]["metrics"]["Recent immigrant salaried"]["approval_rate"] - r2[name]["metrics"][REF]["approval_rate"]),
                        "gap_recent_gig_pp": 100 * (r2[name]["metrics"]["Recent immigrant gig"]["approval_rate"] - r2[name]["metrics"][REF]["approval_rate"]),
                        "auc": r2[name]["auc"]})
    rob = pd.DataFrame(rob); rob.to_csv(os.path.join(CLEAN, "sim_robustness_seeds.csv"), index=False)

    # Robustness C: sensitivity to gig volatility and to the cutoff target
    sens = []
    for cvmean in [0.30, 0.45, 0.60]:
        d3 = generate(seed=MAIN_SEED, gig_cv_mean=cvmean)
        _, t3, r3, _, _ = run_pipeline(d3)
        sens.append({"variation": f"Gig income variation mean = {cvmean:.2f}", "model": "Traditional",
                     "gap_gig_pp": 100 * (r3["Traditional"]["metrics"]["Gig / self-employed"]["approval_rate"] - r3["Traditional"]["metrics"][REF]["approval_rate"]),
                     "gap_recent_gig_pp": 100 * (r3["Traditional"]["metrics"]["Recent immigrant gig"]["approval_rate"] - r3["Traditional"]["metrics"][REF]["approval_rate"])})
    for target in [0.70, 0.80, 0.90]:
        _, t4, r4, _, _ = run_pipeline(df, target=target)
        for name in ["Traditional", "Alternative data"]:
            sens.append({"variation": f"Reference approval target = {int(target*100)}%", "model": name,
                         "gap_gig_pp": 100 * (r4[name]["metrics"]["Gig / self-employed"]["approval_rate"] - r4[name]["metrics"][REF]["approval_rate"]),
                         "gap_recent_gig_pp": 100 * (r4[name]["metrics"]["Recent immigrant gig"]["approval_rate"] - r4[name]["metrics"][REF]["approval_rate"])})
    sens = pd.DataFrame(sens); sens.to_csv(os.path.join(CLEAN, "sim_sensitivity.csv"), index=False)

    S = {"seed": MAIN_SEED, "n_applicants": int(len(df)), "n_train": int(len(train)),
         "n_test": int(len(test)), "overall_true_default_rate": float(df["default"].mean()),
         "results": results, "bootstrap_ci": ci, "z_tests": zt,
         "tree_models": tree_results, "calibration": calib,
         "matched_band": {"n_by_group": matched_n, "approval_rate": matched},
         "logit_traditional_statsmodels": {"pseudo_r2": float(logit.prsquared),
                                           "n_train": int(logit.nobs)},
         "robustness_seeds": rob.to_dict("records"), "sensitivity": sens.to_dict("records")}
    with open(os.path.join(CLEAN, "simulation_numbers.json"), "w") as fh:
        json.dump(S, fh, indent=1, default=str)
    print("SIMULATION (all figures are simulated, not real bank data)")
    print("Applicants:", len(df), "train:", len(train), "test:", len(test),
          "overall true default rate:", round(float(df["default"].mean()), 3))
    print(profiles.to_string(index=False))
    for name in FEATURES:
        print(f"\n{name}: AUC={results[name]['auc']:.3f} accuracy={results[name]['accuracy']:.3f}")
        for g in GROUPS:
            m = results[name]["metrics"][g]
            print(f"  {g:34s} approval={m['approval_rate']:.3f} false_rej={m['false_rejection_rate_creditworthy']:.3f} default_among_approved={m['default_rate_among_approved']:.3f} true_default={m['true_default_rate']:.3f}")
    print("\nTraditional logit (statsmodels, train):")
    print(coef_tab.to_string(index=False))
    print("\nTree models (traditional features):")
    for k, v in tree_results.items():
        print(f"  {k}: AUC={v['auc']:.3f} gap_gig={v['gap_gig_pp']:.1f}pp gap_recent={v['gap_recent_pp']:.1f}pp")
    print("\nPermutation importance (random forest):")
    print(perm_tab.to_string(index=False))
    print("\nMatched band approval (income 50k-70k, DTI 0.25-0.45):", json.dumps(matched, indent=1))
    print("\nRobustness seeds:"); print(rob.to_string(index=False))
    print("\nSensitivity:"); print(sens.to_string(index=False))

if __name__ == "__main__":
    main()
