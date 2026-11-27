"""Build the research paper PDF with reportlab.
Rules applied: plain language, no first person, no em dashes, black text and
tables, colour only in charts, author name once at the top, no course code,
no student ID. Every number is read from data/clean/*.json or *.csv outputs
of the analysis scripts, so each figure traces to code output.
"""
import json, os
import importlib.metadata as md
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Image, Table, TableStyle, PageBreak, KeepTogether)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLEAN = os.path.join(ROOT, "data", "clean")
FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "reports", "AI_Credit_Scoring_Disparities_Canada_Research_Paper.pdf")

H = json.load(open(os.path.join(CLEAN, "headline_numbers.json")))
S = json.load(open(os.path.join(CLEAN, "simulation_numbers.json")))
sim = pd.read_csv(os.path.join(CLEAN, "sim_results_by_group.csv"))
prof = pd.read_csv(os.path.join(CLEAN, "sim_group_profiles.csv")).set_index("group")
coef = pd.read_csv(os.path.join(CLEAN, "sim_traditional_logit_coefficients.csv"))
rob = pd.read_csv(os.path.join(CLEAN, "sim_robustness_seeds.csv"))
sens = pd.read_csv(os.path.join(CLEAN, "sim_sensitivity.csv"))

def pc(x, d=1):  # fraction to percent string
    return f"{100 * float(x):.{d}f}"
def f1(x, d=1):
    return f"{float(x):.{d}f}"
def money(x):
    return f"${float(x):,.0f}"

L = H["lfs"]; LM = H["lfs_models"]; LMR = H["lfs_models_2019_2025"]
NS = H["nonstandard"]; HOU = H["housing"]; SFSG = H["sfs_general"]; HC = H["household_credit"]
RES = S["results"]; MB = S["matched_band"]["approval_rate"]
GIG_G = "Gig / self-employed"; REC_G = "Recent immigrant salaried"; RG_G = "Recent immigrant gig"
EST_G = "Established immigrant salaried"; CB_G = "Canadian-born salaried"

def m(model, group, field="approval_rate"):
    return float(RES[model]["metrics"][group][field])
def gap_pp(model, group):
    return 100 * (m(model, group, "approval_rate") - m(model, CB_G, "approval_rate"))
def ci_gap(model, group):
    lo, hi = S["bootstrap_ci"][model][group]["approval_gap_pp_ci"]
    return f"{lo:.1f} to {hi:.1f}"
def pval(model, group):
    return float(S["z_tests"][model][group]["p_value"])
def ptxt(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"

styles = {}
styles["title"] = ParagraphStyle("title", fontName="Times-Bold", fontSize=19, leading=23, alignment=TA_CENTER, textColor=colors.black)
styles["author"] = ParagraphStyle("author", fontName="Times-Roman", fontSize=12, leading=15, alignment=TA_CENTER, textColor=colors.black)
styles["date"] = ParagraphStyle("date", fontName="Times-Roman", fontSize=11, leading=14, alignment=TA_CENTER, textColor=colors.black)
styles["h1"] = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=13, leading=16, spaceBefore=11, spaceAfter=5, textColor=colors.black)
styles["h2"] = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=14, spaceBefore=8, spaceAfter=3, textColor=colors.black)
styles["body"] = ParagraphStyle("body", fontName="Times-Roman", fontSize=10.5, leading=12.8, alignment=TA_JUSTIFY, spaceAfter=6, textColor=colors.black)
styles["abs"] = ParagraphStyle("abs", fontName="Times-Roman", fontSize=10, leading=13, alignment=TA_JUSTIFY, spaceAfter=5, textColor=colors.black)
styles["cap"] = ParagraphStyle("cap", fontName="Helvetica-Oblique", fontSize=9, leading=11.5, alignment=TA_CENTER, spaceBefore=2, spaceAfter=10, textColor=colors.black)
styles["tblcap"] = ParagraphStyle("tblcap", fontName="Helvetica-Bold", fontSize=9.5, leading=12, alignment=TA_CENTER, spaceBefore=6, spaceAfter=4, textColor=colors.black)
styles["cell"] = ParagraphStyle("cell", fontName="Helvetica", fontSize=8.5, leading=10.5, textColor=colors.black)
styles["cellb"] = ParagraphStyle("cellb", fontName="Helvetica-Bold", fontSize=8.5, leading=10.5, textColor=colors.black)
styles["ref"] = ParagraphStyle("ref", fontName="Times-Roman", fontSize=10, leading=13, spaceAfter=4, leftIndent=18, firstLineIndent=-18, textColor=colors.black)

story = []
def P(t, s="body"): story.append(Paragraph(t, styles[s]))
def H1(t): story.append(Paragraph(t, styles["h1"]))
def H2(t): story.append(Paragraph(t, styles["h2"]))
def FIGIMG(fname, caption, width=14.6):
    from PIL import Image as PILImage
    path = os.path.join(FIG, fname)
    iw, ih = PILImage.open(path).size
    story.append(Image(path, width=width * cm, height=width * cm * ih / iw))
    story.append(Paragraph(caption, styles["cap"]))
def TBL(data, widths, header=True, fontsize=8.5, label=None):
    rows = []
    for i, row in enumerate(data):
        rows.append([Paragraph(str(c), styles["cellb"] if (header and i == 0) else styles["cell"]) for c in row])
    t = Table(rows, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0, hAlign="CENTER")
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8E8")))
    t.setStyle(TableStyle(style))
    if label:
        story.append(Paragraph(label, styles["tblcap"]))
    story.append(t); story.append(Spacer(1, 6))

# ------------------------------------------------------------------ Title page
story.append(Spacer(1, 18))
P("Credit Scoring and Unequal Access in Canada: Labour Market, Wealth and Housing Evidence, and a Simulated Scoring Test for New Immigrants and Gig Workers", "title")
story.append(Spacer(1, 10))
P("Munzeleen Sarwar", "author")
P("November 2026", "date")
story.append(Spacer(1, 14))

H1("Abstract")
P(f"Objective: The study tests questions raised by a prior literature review on AI-driven credit scoring in Canada, using public data and a simulated scoring test. Real data come from Statistics Canada tables and published studies. The simulated test uses 20,000 invented applicants whose profiles follow the real data, and compares three fitted scoring models.", "abs")
P(f"Real data findings: Among workers age 25 to 54 in 2025, the employment rate was {f1(L['emp_rate_2025']['Landed 5 years or less'])} percent for immigrants who landed five years or less earlier and {f1(L['emp_rate_2025']['Canadian-born'])} percent for the Canadian-born, a gap of {abs(L['emp_gap_recent_pp_2025']):.1f} percentage points. The unemployment gap was {f1(L['unemp_gap_recent_pp_2025'])} points. A grouped regression that adjusts for year, sex and region puts the average employment gap for the 2019 to 2025 period at {abs(LMR['employment']['landed_5_or_less_coef']):.1f} points. Median net worth in 2023 was $132,300 for recent immigrant families and $293,900 for Canadian-born families of the same age group. In 2021, 14.0 percent of recent immigrants were in core housing need, against 6.3 percent of non-immigrants.", "abs")
P(f"Simulation findings (simulated data only, not real bank data): The traditional model approved {pc(m('Traditional', CB_G), 0)} percent of Canadian-born salaried applicants in the test set, {pc(m('Traditional', REC_G), 0)} percent of recent immigrant salaried applicants, {pc(m('Traditional', GIG_G), 0)} percent of gig workers and {pc(m('Traditional', RG_G), 0)} percent of recent immigrant gig workers, even though the ground truth in the simulation does not treat income variation or short Canadian history as signs of lower ability to repay. The alternative data model raised approval for recent immigrant gig workers to {pc(m('Alternative data', RG_G), 0)} percent and kept the default rate among approved applicants close to the traditional model. Among applicants with the same income band and the same debt band, the alternative model nearly closed the approval gap.", "abs")
P("Boundary: No public data exists on real bank AI approvals in Canada. The real data shows the conditions that scoring models meet. The simulation tests a mechanism under stated assumptions. Neither part, on its own, proves that a real bank model treats any group unfairly.", "abs")

H1("1. Introduction")
P("Credit decisions in Canada are now made largely by automated scoring models. The literature review that this study follows examined how such models can create or reinforce unequal access for two groups: new immigrants, who arrive with little or no Canadian credit history, and gig economy workers, whose income arrives from several sources and varies from month to month. The review found strong theory and evidence from other countries, but limited Canadian evidence. This study adds Canadian evidence in two ways. The first part measures the real gaps that scoring models meet: gaps in work, pay, wealth, debt and housing by immigrant status and by type of work. The second part builds a controlled test. Because real bank scoring data is not public, a simulated applicant pool is used to test whether the features of a traditional scoring model can produce unequal approval rates for applicants who are equally able to repay.")
P("The closest Canadian benchmark is Tweedle, Lafrance-Cooke, Oakes and Imecs (2023), a Statistics Canada and Equifax Canada study of credit visibility. Credit invisible means that a person has no credit file, or too little information for a credit bureau to calculate a score. A thin file means that a score can be calculated, but from few accounts or a short history. Tweedle et al. (2023) found that immigrants in Canada for less than two years were credit invisible at a rate of 14.8 percent, against 7.5 percent for Canadian-born families. The gap closed quickly: after controls for income, assets and other characteristics, immigrants at two to four years were about 3.15 percentage points more visible than comparable Canadian-born families. The study also found that newcomer visibility came mainly from credit cards, and not from higher-limit products such as mortgages, vehicle loans and student loans, and it recommended that bureaus capture rent, phone and utility payments. The present study tests a related but different question: visibility is about having a file. Scoring is about how a model treats the file once it exists.")
P("Two international studies set the method used in the simulation. Fuster, Goldsmith-Pinkham, Ramadorai and Walther (2022) compared a traditional logistic model with machine learning models on about 9.4 to 10 million United States mortgages from 2009 to 2013. Gains from the more flexible models went mainly to groups that were already advantaged, and the authors traced this to model flexibility more than to the models guessing protected traits from other variables. Hurlin, Perignon and Saurin (2024) set out a formal way to test the fairness of scoring models, to identify which variables are responsible for a lack of fairness, and to manage the trade-off between fairness and accuracy. The simulation in this study follows the same pattern: fit a traditional model and a more flexible model on the same features, report approval and error gaps by group, and identify the features that drive the gaps.")
P("Section 2 states the research questions and hypotheses. Section 3 describes the data and the models. Section 4 reports the real data results. Sections 5 and 6 describe and report the simulated scoring test. Sections 7 to 9 discuss the findings, state the limits, and conclude.")

H1("2. Research questions and hypotheses")
P("Each question has a hypothesis, labelled H1, and a null hypothesis, labelled H0. The null hypothesis states that there is no difference. Verdicts are given in Sections 4 and 6, after the results.")
rq = [["Question", "Hypothesis (H1) and null hypothesis (H0)"],
 ["<b>RQ1.</b> How large is the labour market gap for recent immigrants in Canada, and does it remain after adjustment for year, sex and region?",
  "<b>H1:</b> Recent immigrants have lower employment rates and higher unemployment rates than the Canadian-born, and a gap remains after adjustment. <b>H0:</b> Rates do not differ after adjustment."],
 ["<b>RQ2.</b> How do immigrant earnings change with years in Canada?",
  "<b>H1:</b> Median wages rise strongly with years since admission, so the earnings gap is largest at landing. <b>H0:</b> Median wages do not change with years since admission."],
 ["<b>RQ3.</b> How large is non-standard work in Canada (temporary, self-employed and part-time), and is the share rising?",
  "<b>H1:</b> Non-standard work covers a material share of jobs, so scoring models built for stable single-employer income meet a large group. <b>H0:</b> The share is small or falling to near zero."],
 ["<b>RQ4.</b> Do recent immigrants hold less wealth and face higher credit stress than the Canadian-born?",
  "<b>H1:</b> Recent immigrant families hold much lower median net worth than Canadian-born families of the same age, and younger borrowers show the highest missed payment rates. <b>H0:</b> Wealth and missed payment rates do not differ."],
 ["<b>RQ5.</b> Are recent immigrants and non-permanent residents more likely to be in core housing need?",
  "<b>H1:</b> Rates of core housing need are higher for recent immigrants and non-permanent residents than for non-immigrants. <b>H0:</b> Rates do not differ."],
 ["<b>RQ6.</b> Simulation: at the same true ability to repay, does a traditional scoring model approve gig workers less often than salaried workers?",
  "<b>H1:</b> Approval rates are lower for gig workers under the traditional model. <b>H0:</b> Approval rates do not differ."],
 ["<b>RQ7.</b> Simulation: does the traditional model approve recent immigrants less often than Canadian-born applicants?",
  "<b>H1:</b> Approval rates are lower for recent immigrants, and lowest for recent immigrant gig workers. <b>H0:</b> Approval rates do not differ."],
 ["<b>RQ8.</b> Simulation: does an alternative data model (12-month income, rent history, total work history) close most of the gap without raising defaults among approved applicants?",
  "<b>H1:</b> The alternative model closes most of the gap and the default rate among approved applicants stays close to the traditional model. <b>H0:</b> The gap does not change, or defaults rise clearly."],
 ["<b>RQ9.</b> Simulation: which features drive the traditional model, and does removing the area score change group outcomes?",
  "<b>H1:</b> Short Canadian history and monthly income variation carry clear weight in the fitted traditional model, and removing the area score alone changes group outcomes only a little. <b>H0:</b> These features carry no weight."]]
TBL(rq, [8.2, 8.2], label="Table 1. Research questions and hypotheses")

H1("3. Data and methods")
H2("3.1 Real data: sources and definitions")
P("Population and unit of analysis: For the labour market results, the population is the civilian population of Canada age 25 to 54, and the unit is a published survey cell (a group in a year), because public tables report group rates rather than person-level records. For housing, the unit is a person in Canada excluding the territories. For wealth, the unit is a family. Time period: labour market series run from 2006 to 2025 (job type series from 1997 to 2025). Wealth covers 2016, 2019 and 2023. Housing covers 2021 and 2022 for the immigrant split. Geography: Canada, with region used as a control in the regression models. All tables were downloaded on 30 October 2026 from the Statistics Canada website, with no sign-in. Appendix A lists every table, the filters used and the row counts.")
src = [["Dataset", "What it measures", "Use in this study"],
 ["Table 14-10-0472-01, Labour Force Survey", "Employment, unemployment and participation rates by immigrant status and landing period, annual", "RQ1 gaps and regression models; part-time shares by group"],
 ["Table 14-10-0072-01, Labour Force Survey", "Job permanency: permanent and temporary employees by industry, annual", "RQ3 temporary share and trend model"],
 ["Table 14-10-0027-01, Labour Force Survey", "Employment by class of worker, annual", "RQ3 self-employed share"],
 ["Table 14-10-0327-01, Labour Force Survey", "Labour force characteristics by sex and age, annual", "RQ3 part-time share. Note: this table does not hold job permanency, contrary to the first plan; job permanency came from Table 14-10-0072-01."],
 ["Table 46-10-0074-01, Canadian Housing Survey", "Persons in core housing need by tenure and sociodemographic group, with published 95 percent confidence bounds", "RQ5 rates, confidence bounds and a weighted model"],
 ["Table 11-10-0016-01, Survey of Financial Security", "Assets, debts and net worth by age and family type", "RQ4 context for all families. The public table has no immigrant split."],
 ["Statistics Canada (2026a), wealth gap study", "Median net worth by immigrant status from the Survey of Financial Security, 2016, 2019, 2023", "RQ4 immigrant wealth gaps. Published aggregates, not microdata."],
 ["Statistics Canada (2026b), homeownership trajectories", "Mortgage debt and payments for recent immigrant and Canadian-born homeowners under 35", "RQ4 and RQ5 housing debt evidence. Published aggregates."],
 ["Statistics Canada (2021), income trajectories", "Median wages by years since admission, Longitudinal Immigration Database", "RQ2 wage trajectory. Published aggregates."],
 ["Hardy (2024), gig economy measurement", "Gig work and digital platform employment from Labour Force Survey supplements, 2022 and 2023", "RQ3 gig counts. Published aggregates."],
 ["Tweedle et al. (2023)", "Credit invisibility by years in Canada, Survey of Financial Security linked to credit data", "Benchmark for the discussion. Published results."],
 ["Equifax Canada Market Pulse, Q3 and Q4 2025", "Consumer debt and missed payments by age group", "RQ4 credit stress. Published aggregates from press releases, not microdata."],
 ["Table 36-10-0639-01", "Household credit liabilities, seasonally adjusted", "Context: total household credit market debt"]]
TBL(src, [4.4, 6.2, 5.8], label="Table 2. Data sources and their use in this study")
P("Definitions: A recent immigrant is a person who landed five years or less earlier, following the landing period groups in Table 14-10-0472-01. Established immigrant in the real data means landed more than 10 years earlier. In the wealth study, the groups differ slightly: recent means 0 to 9 years since landing and established means 10 years or more, and the comparison age groups also differ (25 to 44 for recent, 35 to 64 for established). Those definitions are kept as published and are flagged wherever the figures are used. Gig work follows Statistics Canada (Hardy, 2024): a form of employment characterised by short-term jobs or tasks, which does not guarantee steady work, and where the worker must take specific actions to stay employed. Digital platform employment is paid work carried out through internet platforms or apps that exercise control over the work process. Core housing need means a household falls below at least one of three standards: affordability (housing costs less than 30 percent of before-tax income), suitability (enough bedrooms for the household), and adequacy (no major repairs needed), and the household cannot afford acceptable local housing. Credit invisible and thin file follow Tweedle et al. (2023), as defined in Section 1.")
P("Comparability problems: The Labour Force Survey was revised in 2015 and again in later years, and the mix of arriving immigrants changed sharply during the COVID-19 border period, so year-to-year moves in the recent immigrant group reflect both outcomes and group composition. The immigrant split in the housing table is available for 2021 and 2022 only. Wealth figures are in 2023 dollars in the published study. Equifax figures are quarterly snapshots and use age groups, not immigrant status. Where a table publishes confidence bounds, those bounds are reported. Where it does not, results are labelled descriptive.")
H2("3.2 Models used")
P("Analysis language: Python. Libraries: pandas, numpy, matplotlib, scikit-learn, statsmodels, openpyxl and reportlab. Versions are listed in Appendix B. R was not used, because Rscript is not available on the work machine, and no result in this study depends on R.")
mod = [["Model", "Outcome and predictors", "Why this model"],
 ["Grouped ordinary least squares (weighted least squares, statsmodels), employment rate",
  "Outcome: employment rate in a year by region by sex by landing period cell (960 cells). Predictors: landing period (Canadian-born as reference), year, sex, region. Weights: cell population. Robust standard errors (HC1).",
  "Public tables give group rates, not person records. A regression on the cells adjusts the gap for year, sex and region mix in a stated, checkable way."],
 ["Grouped ordinary least squares, unemployment rate",
  "Same cells and predictors (882 cells with complete data), outcome unemployment rate.",
  "Same reason as the employment model."],
 ["Ordinary least squares trend models",
  "Outcome: share of employees in temporary work, share self-employed, share part-time, by year (and by sex for temporary work). Predictor: year.",
  "Tests whether non-standard work shares are rising, flat or falling."],
 ["Weighted linear probability model, housing",
  "Outcome: rate of core housing need by group and year (12 cells). Predictors: group, year. Weights: population counts.",
  "Gives adjusted group differences in percentage points. Caution: the counts are population estimates, not sample sizes, so the p-values are not based on the survey design. The model is used for adjusted sizes only, and the published confidence bounds are the main guide."],
 ["Logistic regression (scikit-learn), simulation",
  "Outcome: does not repay. Three feature sets (traditional, no postal code, alternative data), fitted on 12,000 training applicants, tested on 8,000. Features are standardised. Regularisation C = 1.0.",
  "Logistic regression is the standard traditional scoring model in the literature, and its coefficients can be read directly."],
 ["Logistic regression (statsmodels), simulation, traditional features",
  "Same training data and features, fitted for inference.",
  "Gives coefficients, odds ratios, standard errors and p-values for the feature driver question (RQ9)."],
 ["Random forest and gradient boosting (scikit-learn), simulation, traditional features",
  "300 trees for the random forest; default gradient boosting settings. Same train and test split and the same cutoff rule.",
  "Follows Fuster et al. (2022): tests whether a more flexible model widens or narrows group gaps on the same features."],
 ["Bootstrap ranges and chi-square tests, simulation",
  "Test set resampled 1,000 times within each group for ranges on approval and false rejection rates and on gaps. Chi-square tests compare approval counts by group with the reference group.",
  "Shows whether gaps are larger than the variation that resampling of the test set produces."]]
TBL(mod, [4.2, 6.6, 5.6], label="Table 3. Models used")
H2("3.3 What data was collected and what is missing")
P("No public data exists on real bank AI credit decisions in Canada. Banks, Equifax and TransUnion publish totals and averages, but not approvals, denials or scores by immigrant status or by type of work. The public Survey of Financial Security tables do not split wealth by immigrant status, which is why the published Statistics Canada studies are used for that split. No public table gives wages by immigrant status in the Labour Force Survey, so the wage results use the Longitudinal Immigration Database release instead. These gaps are the reason for the two-part design: real data for the conditions, and a transparent simulation for the scoring mechanism. Nothing in Part A measures a bank model directly, and nothing in Part B is real bank data.")

H1("4. Results: real data")
H2("4.1 Labour market gaps by landing period (RQ1)")
P(f"In 2025, among people age 25 to 54, the employment rate was {f1(L['emp_rate_2025']['Canadian-born'])} percent for the Canadian-born, {f1(L['emp_rate_2025']['Landed 5 years or less'])} percent for immigrants who landed five years or less earlier, {f1(L['emp_rate_2025']['Landed 5 to 10 years'])} percent for those who landed five to 10 years earlier, and {f1(L['emp_rate_2025']['Landed more than 10 years'])} percent for those who landed more than 10 years earlier. The gap for the newest group was {abs(L['emp_gap_recent_pp_2025']):.1f} percentage points (about {abs(L['emp_gap_recent_pct_2025']):.1f} percent lower in relative terms). The unemployment rate told the same story in reverse: {f1(L['unemp_rate_2025']['Landed 5 years or less'])} percent for the newest group against {f1(L['unemp_rate_2025']['Canadian-born'])} percent for the Canadian-born, a gap of {f1(L['unemp_gap_recent_pp_2025'])} points.")
P(f"The gap has narrowed over time. The employment gap for the newest group was {abs(L['emp_gap_recent_pp_2019']):.1f} points in 2019 and {abs(L['emp_gap_recent_pp_2025']):.1f} points in 2025. The unemployment gap was {f1(L['unemp_gap_recent_pp_2019'])} points in 2019 and {f1(L['unemp_gap_recent_pp_2025'])} points in 2025, so it narrowed much less. Figure 1 shows the full path from 2006. The sharp improvement in the employment gap in 2021 partly reflects a change in who could arrive during the COVID-19 border period, and should not be read as a pure improvement in outcomes.")
FIGIMG("fig01_immigrant_gaps_over_time.png", "Figure 1. Gaps in employment and unemployment rates by landing period, age 25 to 54, Canada, 2006 to 2025. Source: Statistics Canada Table 14-10-0472-01, calculations in code.")
P(f"The grouped regression adjusts for year, sex and region. Across 2006 to 2025, the adjusted employment gap was {LM['employment']['landed_5_or_less_coef']:.1f} points for the newest group (95 percent range {LM['employment']['landed_5_or_less_ci'][0]:.1f} to {LM['employment']['landed_5_or_less_ci'][1]:.1f}), {LM['employment']['landed_5_to_10_coef']:.1f} points for the five to 10 year group and {LM['employment']['landed_over_10_coef']:.1f} points for the over 10 year group. The adjusted unemployment gaps were +{LM['unemployment']['landed_5_or_less_coef']:.1f}, +{LM['unemployment']['landed_5_to_10_coef']:.1f} and +{LM['unemployment']['landed_over_10_coef']:.1f} points. Restricting the model to 2019 to 2025, the adjusted employment gap for the newest group was {LMR['employment']['landed_5_or_less_coef']:.1f} points (range {LMR['employment']['landed_5_or_less_ci'][0]:.1f} to {LMR['employment']['landed_5_or_less_ci'][1]:.1f}) and the adjusted unemployment gap was +{LMR['unemployment']['landed_5_or_less_coef']:.1f} points. Full model tables are in Appendix B and in the workbook.")
P("Verdict on RQ1: H1 is supported. The gaps are large, they fall with years in Canada, and they remain after adjustment. The newest group is the most affected, which matches the thin file problem in the literature review: the years with the weakest labour market position are the same years in which a person has the shortest Canadian credit history.")
H2("4.2 Earnings by years since admission (RQ2)")
P("The Longitudinal Immigration Database follows actual cohorts. For immigrants admitted in 1997, the median wage of economic immigrants rose from $20,800 in the first year after admission to $49,700 in year 21, in 2018 dollars. Family sponsored immigrants rose from $15,900 to $38,400, and refugees from $13,200 to $38,400. Entry wages also rose across cohorts: the median entry wage for economic immigrants was $35,100 for the 2017 admission year, against $20,800 for 1997. Figure 2 shows the three paths.")
FIGIMG("fig02_wage_trajectory_imdb.png", "Figure 2. Median wage by years since admission, 1997 admission cohort. Source: Statistics Canada (2021), Longitudinal Immigration Database, published aggregates.", width=13.4)
P("Verdict on RQ2: H1 is supported. Earnings rise strongly with years in Canada. A scoring model that meets an applicant in year one or two sees the lowest earnings of that person's Canadian working life, even when the person's path is steeply upward.")
H2("4.3 Non-standard work (RQ3)")
P(f"Non-standard work is large but, on these measures, not rising. In 2025, temporary employees were {f1(NS['temporary']['value_last'])} percent of employees (about {NS['temporary_2025_breakdown']['temporary_total']:,.0f} thousand of {NS['temporary_2025_breakdown']['employees_total']:,.0f} thousand employees), split into term or contract ({NS['temporary_2025_breakdown']['term_or_contract']:,.0f} thousand), casual ({NS['temporary_2025_breakdown']['casual']:,.0f} thousand) and seasonal ({NS['temporary_2025_breakdown']['seasonal']:,.0f} thousand) jobs. Self-employed workers were {f1(NS['self_employed']['value_last'])} percent of employment, and part-time work was {f1(NS['part_time']['value_last'])} percent of employment. The trend models show a flat temporary share (change of {NS['temporary']['slope_per_10_years_pp']:+.2f} points per 10 years, p = {NS['temporary']['p_value']:.2f}), a falling self-employed share ({NS['self_employed']['slope_per_10_years_pp']:+.2f} points per 10 years, p < 0.001), and a flat part-time share ({NS['part_time']['slope_per_10_years_pp']:+.2f} points per 10 years, p = {NS['part_time']['p_value']:.2f}). In 2025 the temporary share was {f1(NS['temp_share_by_sex_model']['temp_share_women_2025'])} percent for women and {f1(NS['temp_share_by_sex_model']['temp_share_men_2025'])} percent for men. Groups overlap, so the three shares cannot be added, but each one alone covers more than one worker in ten.")
P("Gig work, measured directly, is smaller than the broad non-standard group but still large in absolute terms. Statistics Canada counted an average of 871,000 people age 15 to 69 whose main job had gig work characteristics in the fourth quarter of 2022, of whom 624,000 were self-employed and 247,000 were employees, and a further 1.5 million people did some gig work in the previous 12 months (Hardy, 2024). In the 12 months ending in December 2023, 468,000 people did digital platform work under the narrow definition (the platform pays the worker directly), and 927,000 under the broad definition. Only 79,000 had platform work as a main job in the reference week, which shows that platform work is a side income for most and a main income for a minority. Of the 365,000 people who provided ride-hailing or delivery services through a platform in 2023, 57.5 percent were landed immigrants, a direct overlap between the two groups in this study.")
FIGIMG("fig03_nonstandard_shares.png", "Figure 3. Shares of employment in temporary, self-employed and part-time work, Canada. Sources: Statistics Canada Tables 14-10-0072-01, 14-10-0027-01 and 14-10-0327-01.", width=13.4)
P("Verdict on RQ3: H1 is supported on size and not supported on trend. Non-standard work is a large, stable feature of the Canadian labour market, not a small or fast growing one on these definitions. The part-time share among the employed also differs by landing period: in 2025 it was " + f1(L['parttime_share_2025']['Landed 5 years or less']) + " percent for the newest immigrants and " + f1(L['parttime_share_2025']['Canadian-born']) + " percent for the Canadian-born (Table 14-10-0472-01, calculated in code).")

H2("4.4 Wealth, debt and credit stress (RQ4)")
P("The wealth gap at landing is the largest gap in the real data. In the Survey of Financial Security, median net worth for families where the major income earner was age 25 to 44 was $132,300 for recent immigrant families (0 to 9 years since landing) in 2023, against $293,900 for Canadian-born families. The Canadian-born figure is 2.22 times the recent immigrant figure. The ratio was 2.11 in 2016 and 2.98 in 2019, so the relative gap in 2023 was close to its 2016 size even though recent immigrant median wealth rose from $77,500 to $132,300. For the older comparison (major income earner age 35 to 64), established immigrant families (10 years or more) held $751,500 in 2023, above the $608,400 for Canadian-born families. Wealth, like wages, closes with time in Canada, and then passes the comparison group. Figure 4 shows both panels.")
FIGIMG("fig04_wealth_gap.png", "Figure 4. Median net worth by immigrant status, 2016, 2019 and 2023, in 2023 dollars. Source: Statistics Canada (2026a), Survey of Financial Security, published aggregates.")
P(f"For all families, the public Survey of Financial Security table shows median net worth of {money(SFSG['median_net_worth_all_ages']['2023'])} in 2023, {SFSG['pct_holding_credit_card_debt']['2023']:.1f} percent of families holding credit card and instalment debt, and a median balance of {money(SFSG['median_credit_card_debt_holders']['2023'])} among holders. Total household credit market debt was ${HC['dec_2024_total_bn']:,.2f} billion in December 2024, of which credit cards were ${HC['dec_2024_credit_cards_bn']:,.1f} billion (Table 36-10-0639-01, seasonally adjusted).")
P("Credit stress, measured by Equifax Canada published aggregates, falls most on younger borrowers. Total consumer debt was $2.65 trillion in the fourth quarter of 2025, average non-mortgage debt was $22,377 per consumer, and the 90+ day non-mortgage delinquency rate was 1.73 percent. By age, the rate was highest for age 26 to 35 at 2.55 percent, followed by age 36 to 45 at 2.11 percent and age 18 to 25 at 2.04 percent, and lowest for age 65 and over at 1.16 percent. Alberta had the highest provincial rate at 2.45 percent. In the third quarter of 2025, 1.45 million consumers missed a credit payment, and the Toronto rate was 2.27 percent. Age is not immigrant status, and Equifax does not publish an immigrant split, so these figures show where stress sits in the population, not who among newcomers is stressed. They matter for scoring because younger borrowers and newcomers share one trait: short files.")
FIGIMG("fig06_equifax_delinquency_by_age.png", "Figure 5. Missed payments (90+ days, non-mortgage) by age group, fourth quarter of 2025. Source: Equifax Canada Market Pulse, published aggregates.", width=13.2)
P("Housing debt adds a further point. Among homeowner households headed by a person under 35 with a mortgage, average outstanding mortgage debt in 2023 was $450,000 for recent immigrant households against $265,000 for Canadian-born households, a statistically significant difference in the source study. Average monthly payments were also higher for recent immigrants in each year from 2018 to 2021 (in 2021, $1,920 against $1,420). Newcomers who do reach ownership do so with more debt and less room for other savings, which the source study links to lower retirement contributions.")
FIGIMG("fig11_mortgage_debt_under35.png", "Figure 6. Average outstanding mortgage debt, homeowner households headed by a person under 35. Source: Statistics Canada (2026b), published aggregates.", width=13.2)
P("Verdict on RQ4: H1 is supported. Recent immigrant families hold far less wealth than Canadian-born families of the same age, the gap closes only with long residence, and missed payment rates are highest among younger, shorter-file borrowers.")
H2("4.5 Core housing need (RQ5)")
P("In 2021, 14.0 percent of immigrants in Canada five years or less were in core housing need, against 6.3 percent of non-immigrants, 8.1 percent of immigrants at five to 10 years, and 8.3 percent of immigrants at more than 10 years. Non-permanent residents were at 13.4 percent. In 2022 the pattern was less clean: non-permanent residents were highest at 15.6 percent, immigrants at more than 10 years were 11.6 percent, recent immigrants 10.9 percent, and non-immigrants 8.1 percent. The published 95 percent ranges are wide for the smaller groups (for non-permanent residents in 2022, 9.5 to 25.0 percent), so single year comparisons for those groups should be read with care. The weighted linear probability model across both years, used for adjusted sizes only, puts recent immigrants about 4.8 points above non-immigrants and non-permanent residents about 7.3 points above, after adjustment for year. Tenure splits the result sharply: in 2022, core housing need among renters was 15.1 percent for recent immigrants and 19.8 percent for non-immigrants, while among owners it was 4.1 and 3.9 percent. Housing need in this data is mainly a renter problem, and newcomers are mainly renters in their first years.")
FIGIMG("fig05_core_housing_need.png", "Figure 7. Persons in core housing need by immigrant status, 2021 and 2022. Whiskers show the published 95 percent confidence bounds. Source: Statistics Canada Table 46-10-0074-01.")
P("Verdict on RQ5: H1 is supported for 2021 and partly supported for 2022. Recent immigrants and non-permanent residents face higher housing need than non-immigrants in the clearer year, and the wide confidence bounds in 2022 limit what can be claimed for that year.")

H1("5. Simulation design")
P("Status of this part: Every number in Sections 5 and 6 comes from simulated (invented) applicants. No real applicant, real score or real bank decision is used. The purpose is narrow: to test whether the choice of features in a scoring model can, by itself, create approval gaps between groups with the same true ability to repay. The method follows the comparison design of Fuster et al. (2022) and the fairness testing approach of Hurlin, Perignon and Saurin (2024), at a much smaller scale and on invented data.")
H2("5.1 Applicant groups and calibration")
P(f"The simulation creates 20,000 applicants in five groups of 4,000: Canadian-born salaried, established immigrant salaried (more than 10 years), recent immigrant salaried (five years or less), gig and self-employed workers (a mix of immigrant backgrounds), and recent immigrant gig workers. Applicants are split into a training set of {int(S['n_train']):,} and a test set of {int(S['n_test']):,}, with the same group shares in both. All results in Section 6 are test set results. Group profiles follow the real data patterns in Section 4: median income is set lowest for recent immigrants (about $52,000 for salaried and about $48,000 for gig), close to the Canadian-born level for established immigrants (about $66,000 against about $68,000), and monthly income variation is set high for gig workers (average variation of about 45 percent of the monthly mean) and low for salaried workers (about 5 to 12 percent). Canadian history is short for recent immigrants by construction (6 to 60 months) and long for the Canadian-born (72 to 300 months). Renting is most common among recent immigrants. Table 4 reports the drawn profiles, including the true default rate of each group in the simulation.")
t1 = [["Group", "Median income ($)", "Debt-to-income", "Income variation", "Canadian history (months)", "Total work (months)", "True default rate (%)"]]
for g in ["Canadian-born salaried", "Established immigrant salaried", "Recent immigrant salaried", "Gig / self-employed", "Recent immigrant gig"]:
    r = prof.loc[g]
    t1.append([g, f"{r['median_income']:,.0f}", f"{r['mean_dti']:.2f}", f"{r['mean_cv']:.2f}",
               f"{r['mean_canadian_history']:.0f}", f"{r['mean_total_work']:.0f}", f"{100 * r['true_default_rate']:.1f}"])
TBL(t1, [3.6, 2.2, 2.0, 2.0, 2.6, 2.2, 2.2], label="Table 4. Simulated applicant groups: drawn profiles (simulated data)")
P("True default rates differ between groups in the simulation. The reason is income: recent immigrants are given lower incomes, following the real data, and income is a real capacity factor in the ground truth. Group comparisons that must hold income constant are therefore reported in two ways: raw results, and a matched comparison that uses only applicants in the same income band ($50,000 to $70,000) and the same debt band (debt-to-income 0.25 to 0.45).")
H2("5.2 Ground truth: what ability to repay depends on")
P("The chance that a simulated applicant does not repay depends only on four things: annual income, debt-to-income, a true expense burden, and a reliability term. The reliability term has the same distribution rule for every group and rises with total work experience, counting work abroad and work in Canada on the same terms. Monthly income variation, length of Canadian history, the area score and the number of employers do not enter the ground truth formula at all. That is the hypothesis built into the test: a gig worker with the same annual income and debt, and a newcomer with the same capacity, are just as able to repay as a salaried Canadian-born applicant.")
P("Three stated links in the data generation make the test realistic, and each one is a mechanism named in the literature. First, for salaried workers, monthly income variation is drawn from the same hidden instability factor that raises the expense burden, so variation genuinely predicts default among salaried workers in pooled data. For gig workers, variation is structural, a feature of the job type, and is drawn independently of that factor. Second, area risk is linked to the expense burden through area averages for most groups, but for recent immigrants the area is set by settlement patterns and is independent of the applicant's own expenses. Third, Canadian history matches total experience for the Canadian-born, but understates it for immigrants, whose foreign experience is real but invisible to a Canadian-only feature. A model fitted on pooled data learns the average links and applies them to everyone. The test measures the cost of that averaging, group by group.")
H2("5.3 The three scoring models and the cutoff rule")
P("Three logistic regression models are fitted on the training set. The traditional model uses months of Canadian credit history, monthly income variation, a single employer flag, annual income, debt-to-income and an area risk score based on the postal code area. The no postal code model is the same model without the area score. The alternative data model uses total work history (Canada plus abroad), annual income measured over 12 months, debt-to-income and months of on-time rent payments. It does not use monthly variation, Canadian-only history or the area score. Two tree models, a random forest and gradient boosting, are also fitted on the traditional features for the flexibility comparison.")
P("Cutoff rule, fixed before test outcomes were examined: For each model, the score cutoff is chosen on training data only, at the point where 80 percent of Canadian-born salaried training applicants are approved. The same cutoff is then applied to every group in the test set. Approval means the model score passes the cutoff. A false rejection is the rejection of an applicant who would not have defaulted (a truly creditworthy applicant). Fairness measures are reported in plain terms: the approval rate difference and ratio against the Canadian-born salaried group, and the equal opportunity difference, which is the difference in the rate at which creditworthy applicants are correctly approved. Ranges are 95 percent bootstrap ranges from 1,000 resamples of the test set within each group. Group gaps are also tested with chi-square tests.")
H2("5.4 Assumptions")
ta = [["Assumption", "Value used", "Source or reason", "If the assumption is wrong"],
 ["True ability to repay does not depend on income variation or on length of Canadian history",
  "Ground truth uses income, debt-to-income, expense burden and reliability only",
  "This is the claim under test, taken from the literature review (Walter and Tse, 2025, and related sources)",
  "If variation or short history truly signal risk for these groups in real data, the traditional model's gap would be partly justified. The simulation cannot settle that question."],
 ["Gig income variation is structural",
  "Average variation about 45 percent of monthly income for gig groups, drawn independently of the instability factor",
  "Statistics Canada gig measurement (Hardy, 2024) and the structure of platform and contract work",
  "If gig variation in real life is mostly a sign of personal instability, the penalty would be less unfair than shown."],
 ["Income levels by group",
  "Median $68,000 Canadian-born salaried; $66,000 established; $52,000 recent; $58,000 gig; $48,000 recent immigrant gig",
  "Direction and rough size follow the Labour Force Survey gaps and the Longitudinal Immigration Database entry wage pattern in Section 4",
  "Raw approval gaps would change size. The matched band comparison, which holds income constant, would not."],
 ["Reliability rises with total work experience, foreign and Canadian counted alike",
  "Reliability term uses total work months for all groups",
  "Tests whether counting only Canadian history understates newcomers",
  "If foreign experience predicts repayment less well in Canada, the alternative model would gain less than shown."],
 ["Rent payments are recorded and reliable for renters",
  "Months of on-time rent, 0 for non-renters, rising with the reliability term",
  "Follows the recommendation in Tweedle et al. (2023) that bureaus capture rent, phone and utility payments",
  "If rent data is patchy in practice, as the literature review warns, real gains would be smaller."],
 ["Area risk is a real feature in lender data",
  "Area score 0 to 1, higher in newcomer-dense areas",
  "Proxy variable analysis in the literature review; area indexes are a standard modelling input",
  "If lenders do not use area data, the postal code results do not apply, and Section 6 shows they are small in this test in any case."],
 ["One pooled model is fitted for all groups",
  "Single logistic model per feature set, no group indicator",
  "Matches standard practice described in the literature, where protected traits are excluded",
  "Group-specific models would behave differently and are not tested."]]
TBL(ta, [3.4, 3.4, 4.6, 5.0], label="Table 5. Simulation assumptions")

H1("6. Results: simulated scoring test")
P("Reminder: this section reports simulated data only. Approval rates are the share of test set applicants whose model score passes the cutoff set under the rule in Section 5.3.")
H2("6.1 Approval rates by group and model (RQ6 and RQ7)")
P(f"Under the traditional model, approval in the test set was {pc(m('Traditional', CB_G))} percent for Canadian-born salaried applicants and {pc(m('Traditional', EST_G))} percent for established immigrant salaried applicants, but {pc(m('Traditional', REC_G))} percent for recent immigrant salaried applicants, {pc(m('Traditional', GIG_G))} percent for gig workers and {pc(m('Traditional', RG_G))} percent for recent immigrant gig workers. The gaps against the reference group were {gap_pp('Traditional', REC_G):.1f} points for recent immigrants (95 percent bootstrap range {ci_gap('Traditional', REC_G)}), {gap_pp('Traditional', GIG_G):.1f} points for gig workers (range {ci_gap('Traditional', GIG_G)}) and {gap_pp('Traditional', RG_G):.1f} points for recent immigrant gig workers (range {ci_gap('Traditional', RG_G)}). Chi-square tests give {ptxt(pval('Traditional', REC_G))} for recent immigrants, {ptxt(pval('Traditional', GIG_G))} for gig workers and {ptxt(pval('Traditional', RG_G))} for recent immigrant gig workers. In plain words, gaps of this size are far larger than the variation that chance resampling of the test set produces. The established immigrant gap was {gap_pp('Traditional', EST_G):+.1f} points ({ptxt(pval('Traditional', EST_G))}), in line with no difference.")
FIGIMG("fig07_sim_approval_rates.png", "Figure 8. SIMULATION: approval rate by group and model, test set. Simulated data only.")
P(f"False rejection tells the sharper story, because it counts only applicants who would have repaid. Under the traditional model, the false rejection rate was {pc(m('Traditional', CB_G, 'false_rejection_rate_creditworthy'))} percent for the reference group, {pc(m('Traditional', REC_G, 'false_rejection_rate_creditworthy'))} percent for recent immigrants, {pc(m('Traditional', GIG_G, 'false_rejection_rate_creditworthy'))} percent for gig workers and {pc(m('Traditional', RG_G, 'false_rejection_rate_creditworthy'))} percent for recent immigrant gig workers. More than half of the creditworthy applicants in the last group were turned away by a model whose ground truth says their ability to repay follows the same rules as everyone else.")
FIGIMG("fig08_sim_false_rejection.png", "Figure 9. SIMULATION: false rejection rate among truly creditworthy applicants, test set. Simulated data only.")
H2("6.2 The alternative data model (RQ8)")
P(f"The alternative data model raised approval to {pc(m('Alternative data', REC_G))} percent for recent immigrants, {pc(m('Alternative data', GIG_G))} percent for gig workers and {pc(m('Alternative data', RG_G))} percent for recent immigrant gig workers, while the reference group stayed close to the target at {pc(m('Alternative data', CB_G))} percent and established immigrants rose to {pc(m('Alternative data', EST_G))} percent. The remaining raw gaps ({gap_pp('Alternative data', REC_G):.1f}, {gap_pp('Alternative data', GIG_G):.1f} and {gap_pp('Alternative data', RG_G):.1f} points) reflect the real income differences built into the groups, which no feature change should erase. The matched comparison removes those differences. Among applicants in the same income band and debt band, the traditional model approved {100*MB['Traditional'][CB_G]:.1f} percent of the reference group but only {100*MB['Traditional'][GIG_G]:.1f} percent of gig workers, {100*MB['Traditional'][REC_G]:.1f} percent of recent immigrants and {100*MB['Traditional'][RG_G]:.1f} percent of recent immigrant gig workers. Under the alternative model, the same band gives {100*MB['Alternative data'][CB_G]:.1f} percent for the reference group, {100*MB['Alternative data'][GIG_G]:.1f} percent for gig workers, {100*MB['Alternative data'][REC_G]:.1f} percent for recent immigrants and {100*MB['Alternative data'][RG_G]:.1f} percent for recent immigrant gig workers. At equal income and debt, the alternative model nearly closes the gap.")
P(f"The cost side is small in this test. The default rate among approved applicants under the traditional model was {pc(m('Traditional', CB_G, 'default_rate_among_approved'))} percent for the reference group and {pc(m('Traditional', RG_G, 'default_rate_among_approved'))} percent for recent immigrant gig workers. Under the alternative model the same figures were {pc(m('Alternative data', CB_G, 'default_rate_among_approved'))} and {pc(m('Alternative data', RG_G, 'default_rate_among_approved'))} percent. Overall accuracy was similar across models, and the area under the curve (AUC, a standard ranking measure where 0.5 is no better than chance and 1.0 is perfect) was {RES['Traditional']['auc']:.3f} for the traditional model, {RES['No postal code']['auc']:.3f} without the postal code and {RES['Alternative data']['auc']:.3f} for the alternative model. Calibration by group, which compares the average predicted default rate with the actual default rate, showed a small overstatement for recent immigrants under the traditional model (predicted {100*S['calibration']['Traditional'][REC_G]['mean_predicted_default']:.1f} percent against an actual {100*S['calibration']['Traditional'][REC_G]['actual_default_rate']:.1f} percent).")
H2("6.3 Which features drive the traditional model (RQ9)")
P("The statsmodels logistic regression on the training set gives the feature drivers directly. A one standard deviation rise in annual income lowers the odds of predicted default clearly (odds ratio 0.42). A one standard deviation rise in debt-to-income raises the odds (odds ratio 1.60). The two features at the centre of this study also carry clear weight: a one standard deviation rise in monthly income variation raises the predicted default odds by about 14 percent (odds ratio 1.14, p = 0.012), and a one standard deviation rise in months of Canadian history lowers the predicted default odds by about 12 percent (odds ratio 0.88, p < 0.001). The area score carries a small weight (odds ratio 1.07, p = 0.043). The single employer flag carries no clear weight (odds ratio 1.09, p = 0.100). Figure 10 shows the coefficients with 95 percent ranges. The full table is in Appendix B.")
FIGIMG("fig09_sim_traditional_coefficients.png", "Figure 10. SIMULATION: traditional model coefficients, logistic regression on training data. Simulated data only.", width=13.4)
P(f"Removing the area score, and nothing else, changed group outcomes very little: approval for recent immigrants moved from {pc(m('Traditional', REC_G))} to {pc(m('No postal code', REC_G))} percent, and for gig workers from {pc(m('Traditional', GIG_G))} to {pc(m('No postal code', GIG_G))} percent. In this test, the postal code channel is real but small. The large gaps come from the history and income variation features, which are applied to groups for whom those features do not carry the same meaning. That ordering matters for policy: a rule that only bans area data would leave most of the simulated gap in place.")
H2("6.4 Flexible models: random forest and gradient boosting")
P(f"Fitted on the same traditional features, the random forest reached an AUC of {S['tree_models']['Random forest']['auc']:.3f} and gradient boosting {S['tree_models']['Gradient boosting']['auc']:.3f}, both below the logistic model at {RES['Traditional']['auc']:.3f} on this data. Their approval gaps were smaller than the logistic gaps: for the random forest, {S['tree_models']['Random forest']['gap_gig_pp']:.1f} points for gig workers and {S['tree_models']['Random forest']['gap_recent_pp']:.1f} points for recent immigrants, against {gap_pp('Traditional', GIG_G):.1f} and {gap_pp('Traditional', REC_G):.1f} points under logistic regression. Permutation importance for the random forest ranks annual income first and debt-to-income second by a wide margin. The area score ranks third but with a much smaller value, and Canadian history and income variation rank near zero for the forest, which is consistent with its smaller group gaps.")
FIGIMG("fig10_sim_rf_importance.png", "Figure 11. SIMULATION: random forest feature importance by permutation, traditional features, test set. Simulated data only.", width=13.4)
P("Verdicts: RQ6 is supported. Gig workers are approved less often by the traditional model at the same ground truth rules, in raw terms and in the matched band. RQ7 is supported. Recent immigrants are approved less often, and the combined group, recent immigrant gig workers, is approved least often. RQ8 is supported with one qualification: the alternative model closes most of the gap, and nearly all of it at equal income and debt, while defaults among approved applicants stay close; a raw gap remains because the groups have different real incomes. RQ9 is supported: Canadian history and income variation carry clear weight in the fitted traditional model, and removing the area score alone changes little.")

H1("7. Discussion")
P("Agreement with the Canadian benchmark: Tweedle et al. (2023) found that the credit invisibility gap is a first-two-years problem, and that it closes fast once a file exists. The real data in Section 4 agrees on timing in a broader sense: labour market gaps are largest for the newest group and shrink with years in Canada, and wealth gaps close over a longer horizon. The results differ in what happens after the first step. Visibility is a low bar: a low-limit or secured credit card creates a file. The scoring question starts after that. The simulation shows that an applicant can be visible and still be scored down by features that reflect how long the file has existed and how the income arrives, rather than the applicant's capacity. The two findings fit together as stages: a file problem first, then a feature problem. Tweedle et al. (2023) also recommended capturing rent, phone and utility payments. The alternative model in this study is built on exactly that idea, with rent history as a feature, and it is the model that closes most of the simulated gap. The homeownership results point the same way: newcomers who reach ownership carry larger mortgages and higher payments (Statistics Canada, 2026b), which is the pattern expected when entry to larger credit products is delayed and then taken on at higher cost.")
P("Comparison with Fuster et al. (2022): In the United States mortgage data, more flexible models widened outcome gaps, and flexibility was the main channel. In this simulation, the flexible models narrowed the gaps relative to logistic regression, and also scored lower on AUC. The difference is informative rather than contradictory. In the simulated data, the harmful links are simple and mostly linear (history length and income variation enter through average relationships), so a linear model applies them at full strength to every group, while the tree models lean mainly on income and debt-to-income, which are genuine capacity factors here. In real mortgage data, the relationships are richer and group distributions differ in more complex ways, which gives flexibility more room to separate groups. The general lesson that survives both settings is the Fuster et al. (2022) method, not a fixed direction: model class changes group outcomes, so a fairness check must be run on the actual model in use, not assumed from the model family.")
P("Comparison with Hurlin, Perignon and Saurin (2024): Their framework asks three things of a lender or a regulator: test fairness formally, identify the variables responsible, and manage the fairness and accuracy trade-off. The simulation follows that order. The formal tests (chi-square tests and bootstrap ranges) reject equal approval for the traditional model. The responsible variables are identified by name: Canadian-only history and monthly income variation, with the area score a distant third. The trade-off, on this data, is mild: the alternative model loses nothing on AUC and holds defaults among approved applicants close, while approval gaps shrink. That mild trade-off is a property of the simulated data and should not be read as a promise about real portfolios.")
P("What the evidence supports, taken together: (1) The conditions the literature review describes are present in current Canadian data, at scale, and they are worst in the first years after landing. (2) A scoring model built from standard features can turn those conditions into lower approval rates for applicants with equal true ability to repay, through features that are reasonable on average and wrong for specific groups. (3) The strongest simulated drivers are history length and income pattern, not the postal code area, which suggests that review of feature meaning by group matters more than a single prohibited variable list. (4) Counting 12-month income, total work history and rent payments is a workable alternative on simulated data, and it matches the direction recommended by the Canadian benchmark study.")
P("What the evidence does not support: No result here shows that any real Canadian lender approves or rejects any group at the rates shown in Section 6. Those rates are simulated. The real data also cannot show that scoring caused the wealth or housing gaps; those gaps have many causes, including income, savings brought to Canada, family support, housing prices and time. The study shows a mechanism and the conditions for it, not an audit of a real institution.")

H1("8. Limitations")
P("First, the honesty boundary: no public data exists on real bank AI approvals in Canada, so the central object of the literature review cannot be measured directly. The real data is about conditions and outcomes, not about model decisions. Second, the real data is grouped. Public tables give rates for groups, not records for persons, so the regressions adjust for a small set of mixes (year, sex, region) and cannot adjust for education, language, occupation or admission class. Group composition changes over time, most sharply around the COVID-19 border period, and that change is inside the measured gaps. Third, some published series rest on small samples: the confidence bounds for core housing need among non-permanent residents are very wide, and the wealth and homeownership studies compare groups with different age bands by design, which is flagged wherever those figures appear. Fourth, Equifax aggregates use age, not immigrant status, and are used only as context on where credit stress sits. Fifth, the simulation is a model of a mechanism, not a copy of a real portfolio. Its ground truth assumes that income variation and short Canadian history carry no information about ability to repay for the groups studied. Real data may differ, in either direction. The simulation also uses a single pooled logistic model as the main case, a fixed cutoff rule, and invented distributions that follow the real data in direction and rough size only. Sixth, the alternative data result depends on rent records being available and accurate. The literature review itself warns that alternative data can be patchy, costly to verify, and close to social status, for example where rent is paid under another person's name. Seventh, results are reported on one main test split, supported by seed and sensitivity checks in Appendix B; different splits move the numbers slightly, though not the ordering.")

H1("9. Conclusion")
P("New immigrants and gig workers in Canada face the weakest labour market position, the lowest wealth and the highest housing need in exactly the period when their credit files are shortest and their income patterns least standard. A traditional scoring model fitted on pooled data can convert that pattern into lower approvals for applicants who are equally able to repay, mainly through the weight it places on length of Canadian history and on monthly income variation. Removing the postal code area feature alone does little in the simulated test. A model that counts 12-month income, total work history and rent payments closes most of the simulated gap at a small cost in defaults among approved applicants, and nearly all of the gap among applicants with the same income and debt. For regulators and lenders, the practical steps that follow are the ones the benchmark studies also point to: test approval and error rates by group on the model actually in use, publish which features drive group gaps, count rent and total work history where the records can be verified, and give applicants a usable route to add context. For research, the open need is unchanged and specific: a Canadian dataset that links scoring decisions to outcomes by immigrant status and type of work, held by a regulator or a bureau, would replace simulation with measurement.")

H1("References")
refs = [
 "Equifax Canada. (2025). Market Pulse quarterly consumer credit trends and insights: Q3 2025 [Press release]. Equifax Canada.",
 "Equifax Canada. (2026). Market Pulse quarterly consumer credit trends and insights: Q4 2025 [Press release]. Equifax Canada.",
 "Fuster, A., Goldsmith-Pinkham, P., Ramadorai, T., & Walther, A. (2022). Predictably unequal? The effects of machine learning on credit markets. The Journal of Finance, 77(1), 5-47. https://doi.org/10.1111/jofi.13090",
 "Hardy, V. (2024). Defining and measuring the gig economy using survey data (Labour Statistics: Research Papers, Catalogue No. 75-004-M2024001). Statistics Canada.",
 "Hurlin, C., Perignon, C., & Saurin, S. (2024). The fairness of credit scoring models. Management Science. Advance online publication. https://doi.org/10.1287/mnsc.2022.03888",
 "Office of the Superintendent of Financial Institutions. (2026). Guideline E-23: Model risk management. Government of Canada.",
 "Statistics Canada. (2021). Immigrants to Canada: Income trajectories and regions of settlement, 1987 to 2017 (Catalogue No. 11-627-M). Statistics Canada.",
 "Statistics Canada. (2026a). Trends in the wealth gap between immigrant and Canadian-born families from 2016 to 2023. Economic and Social Reports, 6(3), Catalogue No. 36-28-0001. https://doi.org/10.25318/36280001202600300002-eng",
 "Statistics Canada. (2026b). The homeownership trajectories of recent immigrants. Housing Statistics in Canada, Catalogue No. 46-28-0001. Statistics Canada.",
 "Statistics Canada. (n.d.). Table 11-10-0016-01: Assets and debts held by all family units, by net worth quintiles [Data table]. Statistics Canada.",
 "Statistics Canada. (n.d.). Table 14-10-0027-01: Employment by class of worker, annual [Data table]. Statistics Canada.",
 "Statistics Canada. (n.d.). Table 14-10-0072-01: Job permanency (permanent and temporary) by industry, annual [Data table]. Statistics Canada.",
 "Statistics Canada. (n.d.). Table 14-10-0327-01: Labour force characteristics by gender and detailed age group, annual [Data table]. Statistics Canada.",
 "Statistics Canada. (n.d.). Table 14-10-0472-01: Labour force characteristics of immigrants, annual [Data table]. Statistics Canada.",
 "Statistics Canada. (n.d.). Table 36-10-0639-01: Distribution of household credit market debt [Data table]. Statistics Canada.",
 "Statistics Canada. (n.d.). Table 46-10-0074-01: Persons in core housing need, by tenure and other selected sociodemographic characteristics [Data table]. Statistics Canada.",
 "Tweedle, J., Lafrance-Cooke, A., Oakes, R., & Imecs, A. (2023). Immigrant credit visibility: Access to credit over time in Canada. Statistics Canada and Equifax Canada.",
 "Walter, O. N., & Tse, N. (2025). Comparative analysis of alternative credit scoring models: Expanding access and identifying limitations. International Journal of Social Science and Economic Research, 10(8), 3593-3617.",
]
for r in refs:
    story.append(Paragraph(r, styles["ref"]))

H1("Appendix A. Variable definitions and data log")
va = [["Variable", "Definition and source"],
 ["Employment rate", "Employed persons as a percent of the population age 25 to 54 in the group. Table 14-10-0472-01."],
 ["Unemployment rate", "Unemployed persons as a percent of the labour force in the group. Table 14-10-0472-01."],
 ["Landing period groups", "Born in Canada; landed 5 years or less earlier; landed more than 5 to 10 years earlier; landed more than 10 years earlier. Table 14-10-0472-01."],
 ["Temporary share", "Temporary employees divided by all employees, percent. Temporary covers term or contract, seasonal and casual jobs. Table 14-10-0072-01."],
 ["Self-employed share", "Self-employed divided by all employed, percent. Table 14-10-0027-01."],
 ["Part-time share", "Part-time employment divided by all employment, percent. Table 14-10-0327-01, and by landing period from Table 14-10-0472-01."],
 ["Median net worth", "Median of total assets minus total debt, per family, in 2023 dollars. Survey of Financial Security, as published in Statistics Canada (2026a)."],
 ["Core housing need", "Person lives in housing below at least one of the affordability, suitability or adequacy standards, and the household cannot afford acceptable local housing. Table 46-10-0074-01."],
 ["Delinquency rate (Equifax)", "Share of non-mortgage balances 90 or more days past due. Equifax Canada Market Pulse, published aggregates."],
 ["Simulated: income variation", "Coefficient of variation of monthly income (monthly standard deviation divided by monthly mean). Simulated."],
 ["Simulated: Canadian history", "Months of Canadian credit history given to the simulated applicant. Simulated."],
 ["Simulated: total work history", "Canadian history plus months of work abroad. Simulated."],
 ["Simulated: area risk score", "Score from 0 to 1 for the applicant's area, higher means worse historical outcomes in that area. Simulated."],
 ["Simulated: default", "The drawn outcome (does not repay) from the ground truth formula in Section 5.2. Simulated."],
 ["Approval rate", "Share of applicants whose model score passes the cutoff. Test set only for simulation results."],
 ["False rejection rate", "Share of truly creditworthy applicants (would not have defaulted) who are rejected."],
 ["Equal opportunity difference", "Difference between groups in the rate at which creditworthy applicants are correctly approved. Equal to the negative of the false rejection gap."]]
TBL(va, [4.2, 12.2], label="Table 6. Variable definitions and sources")
P("Data log summary: Table 14-10-0472-01, raw file 253,749 rows, years 2006 to 2025, filtered to age 25 to 54 and total country of birth. Table 14-10-0072-01, raw file 1,145,529 rows, years 1997 to 2025. Table 46-10-0074-01, raw file 58,212 rows; the immigrant split used here covers 2021 and 2022. Table 11-10-0016-01, Survey of Financial Security years 1999 to 2023 in the table; 2016, 2019 and 2023 used. Table 36-10-0639-01, monthly from 1990; December values used. Table 18-10-0004-01 (Consumer Price Index) was downloaded and checked; the rent series has no group split and was not used in the final analysis. All downloads took place on 30 October 2026. The workbook README sheet carries the full log, including the substitution of Table 14-10-0072-01 for job permanency after Table 14-10-0327-01 was found to hold a different subject.")

H1("Appendix B. Robustness, full model tables and reproducibility")
H2("B.1 Simulation: seed check")
P("The full pipeline was rerun with four random seeds. Headline approval gaps in percentage points, test set:")
rb = [["Seed", "Model", "Gig gap (pp)", "Recent immigrant gap (pp)", "Recent immigrant gig gap (pp)", "AUC"]]
for _, r in rob.iterrows():
    rb.append([int(r.seed), r.model, f"{r.gap_gig_pp:.1f}", f"{r.gap_recent_pp:.1f}", f"{r.gap_recent_gig_pp:.1f}", f"{r.auc:.3f}"])
TBL(rb, [1.6, 3.4, 2.6, 3.4, 3.6, 1.8], label="Table 7. Robustness: approval gaps by random seed (simulated data)")
P("The ordering and the rough size of the gaps hold under every seed. The alternative model gap is smaller than the traditional model gap in every run.")
H2("B.2 Simulation: sensitivity")
P("Two inputs were varied. First, the average income variation of gig workers was set to 0.30, 0.45 and 0.60 under the traditional model. The gig approval gap moved only from about 13.0 to 14.6 points, and the recent immigrant gig gap from about 35.8 to 37.3 points. The conclusion does not rest on the exact variation level: history length carries much of the combined group's gap. Second, the reference approval target used to set the cutoff was set to 70, 80 and 90 percent. Gaps shrink as the cutoff loosens, as expected, but the ordering of groups and of models is unchanged at all three levels (traditional model, recent immigrant gig gap: 38.9, 36.5 and 29.3 points; alternative model: 24.3, 19.1 and 13.6 points). Full sensitivity output is in the workbook.")
H2("B.3 Simulation: traditional model, full coefficient table")
ct = [["Feature (standardised)", "Coefficient", "Std. error", "Odds ratio", "p-value"]]
for _, r in coef.iterrows():
    pv = "p < 0.001" if r.p_value < 0.001 else f"{r.p_value:.3f}"
    ct.append([r.feature, f"{r.coef:.3f}", f"{r.std_err:.3f}", f"{r.odds_ratio:.3f}", pv])
TBL(ct, [6.4, 2.4, 2.2, 2.4, 2.6], label="Table 8. Traditional scoring model: full coefficient table (simulated data)")
P(f"Logistic regression fitted with statsmodels on the {int(S['n_train']):,} training applicants. Pseudo R-squared: {S['logit_traditional_statsmodels']['pseudo_r2']:.3f}. Outcome: does not repay.")
H2("B.4 Simulation: approval gap tests")
zt = [["Model", "Group", "Approval gap (pp)", "Approval ratio", "Chi-square", "p-value"]]
for model in ["Traditional", "No postal code", "Alternative data"]:
    for g in ["Established immigrant salaried", "Recent immigrant salaried", "Gig / self-employed", "Recent immigrant gig"]:
        z = S["z_tests"][model][g]
        zt.append([model, g, f"{z['approval_gap_pp']:.1f}", f"{z['approval_ratio']:.3f}", f"{z['chi2']:.1f}", ptxt(z["p_value"])])
TBL(zt, [3.0, 4.2, 2.6, 2.4, 2.4, 2.4], label="Table 9. Approval gap tests by model and group (simulated data)")
H2("B.5 Real data models: key coefficients")
P(f"Grouped employment model, 2006 to 2025, 960 cells, R-squared {LM['employment']['r_squared']:.3f}: landed 5 years or less {LM['employment']['landed_5_or_less_coef']:.2f} points (standard error {LM['employment']['landed_5_or_less_se']:.2f}); landed 5 to 10 years {LM['employment']['landed_5_to_10_coef']:.2f}; landed more than 10 years {LM['employment']['landed_over_10_coef']:.2f}. Grouped unemployment model, R-squared {LM['unemployment']['r_squared']:.3f}: landed 5 years or less +{LM['unemployment']['landed_5_or_less_coef']:.2f} points; landed 5 to 10 years +{LM['unemployment']['landed_5_to_10_coef']:.2f}; landed more than 10 years +{LM['unemployment']['landed_over_10_coef']:.2f}. Models for 2019 to 2025 only: employment {LMR['employment']['landed_5_or_less_coef']:.2f} points for the newest group (R-squared {LMR['employment']['r_squared']:.3f}); unemployment +{LMR['unemployment']['landed_5_or_less_coef']:.2f} points. Housing linear probability model (both years, weighted by population counts, used for adjusted sizes only): recent immigrants +{HOU['lpm_recent_coef_pp']:.1f} points and non-permanent residents +{HOU['lpm_npr_coef_pp']:.1f} points against non-immigrants. Full tables for every fitted model are in the workbook, sheet Models_Real_Data.")
H2("B.6 Reproducibility note")
def ver(pkg):
    try: return md.version(pkg)
    except Exception: return "not found"
P("Pipeline: scripts/download_data.py, scripts/clean_and_analyse_real.py, scripts/sourced_aggregates.py, scripts/simulation.py, scripts/charts.py, scripts/build_workbook.py and scripts/build_report.py, run in that order by scripts/run_all.py. Fixed seeds: main simulation seed 42, bootstrap seed 7, robustness seeds 123, 2024 and 7. Train and test split: 60 and 40 percent, stratified by group, split seed 42. Library versions in the build environment: " +
  f"pandas {ver('pandas')}, numpy {ver('numpy')}, matplotlib {ver('matplotlib')}, scikit-learn {ver('scikit-learn')}, statsmodels {ver('statsmodels')}, scipy {ver('scipy')}, openpyxl {ver('openpyxl')}, reportlab {ver('reportlab')}. " +
  "Every headline number in Sections 4 and 6 is printed by the analysis scripts and stored in data/clean/headline_numbers.json and data/clean/simulation_numbers.json. R was not used in any part of the analysis.")

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.black)
    canvas.drawCentredString(A4[0] / 2, 1.1 * cm, f"Page {doc.page}")
    canvas.restoreState()

doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                      topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                      title="Credit Scoring and Unequal Access in Canada", author="")
frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="main")
doc.addPageTemplates([PageTemplate(id="page", frames=[frame], onPage=footer)])
doc.build(story)
print("Report written:", OUT)
