"""Published aggregate figures, recorded from sources that were opened and
read in full during this project (30 October 2026). These are published
aggregates, not microdata. Each row carries its source so the workbook and
report can trace it. Run after clean_and_analyse_real.py.
"""
import os
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLEAN = os.path.join(ROOT, "data", "clean")
rows = []
def add(dataset, item, group, period, value, unit, source, detail):
    rows.append({"Dataset": dataset, "Item": item, "Group": group, "Period": period,
                 "Value": value, "Unit": unit, "Source": source, "Source detail": detail})

WEALTH = "Statistics Canada (2026a), Trends in the wealth gap between immigrant and Canadian-born families from 2016 to 2023, Economic and Social Reports, Catalogue 36-28-0001, Table 1. Survey of Financial Security 2016, 2019, 2023. Values in 2023 dollars."
for yr, rec, cb, est, cbe in [(2016, 77500, 163700, 593400, 541300),
                              (2019, 65800, 195800, 588500, 558800),
                              (2023, 132300, 293900, 751500, 608400)]:
    add("Wealth gap (SFS study)", "Median net worth, major income earner age 25 to 44", "Recent immigrant families (0 to 9 years)", str(yr), rec, "dollars (2023)", WEALTH, "Table 1, top panel")
    add("Wealth gap (SFS study)", "Median net worth, major income earner age 25 to 44", "Canadian-born families", str(yr), cb, "dollars (2023)", WEALTH, "Table 1, top panel")
    add("Wealth gap (SFS study)", "Median net worth, major income earner age 35 to 64", "Established immigrant families (10 years or more)", str(yr), est, "dollars (2023)", WEALTH, "Table 1, bottom panel")
    add("Wealth gap (SFS study)", "Median net worth, major income earner age 35 to 64", "Canadian-born families", str(yr), cbe, "dollars (2023)", WEALTH, "Table 1, bottom panel")

HOME = "Statistics Canada (2026b), The homeownership trajectories of recent immigrants, Housing Statistics in Canada, Catalogue 46-28-0001. Households headed by a person under 35 with a mortgage on the principal residence."
for yr, rec, cb in [(2016, 320000, 230000), (2018, 305000, 220000), (2019, 315000, 240000),
                    (2021, 330000, 260000), (2022, 400000, 310000), (2023, 450000, 265000)]:
    add("Homeownership trajectories", "Average outstanding mortgage debt, under 35", "Recent immigrant households", str(yr), rec, "dollars", HOME, "Appendix A, Table A.1")
    add("Homeownership trajectories", "Average outstanding mortgage debt, under 35", "Canadian-born households", str(yr), cb, "dollars", HOME, "Appendix A, Table A.1")
for yr, rec, cb in [(2017, 1355, 1275), (2018, 1640, 1335), (2019, 1700, 1375),
                    (2020, 2060, 1370), (2021, 1920, 1420)]:
    add("Homeownership trajectories", "Average monthly mortgage payment, under 35", "Recent immigrant households", str(yr), rec, "dollars per month", HOME, "Table 3")
    add("Homeownership trajectories", "Average monthly mortgage payment, under 35", "Canadian-born households", str(yr), cb, "dollars per month", HOME, "Table 3")
add("Homeownership trajectories", "Homeownership rate in fifth year after admission, Ontario", "Recent immigrants", "2018", 35.7, "percent", HOME, "Key findings")
add("Homeownership trajectories", "Homeownership rate in fifth year after admission, Ontario", "Recent immigrants", "2021", 40.2, "percent", HOME, "Key findings")
add("Homeownership trajectories", "Homeownership rate in fifth year after admission, Ontario", "Canadian-born individuals", "2018", 50.7, "percent", HOME, "Key findings")
add("Homeownership trajectories", "Homeownership rate in fifth year after admission, Ontario", "Canadian-born individuals", "2021", 47.8, "percent", HOME, "Key findings")
add("Homeownership trajectories", "Median purchase price, first-time buyers, British Columbia", "Recent immigrant buyers", "2021", 660000, "dollars", HOME, "Table 1")
add("Homeownership trajectories", "Median purchase price, first-time buyers, British Columbia", "Canadian-born buyers", "2021", 580000, "dollars", HOME, "Table 1")

TWEEDLE = "Tweedle, Lafrance-Cooke, Oakes and Imecs (2023), Immigrant Credit Visibility: Access to credit over time in Canada, Statistics Canada and Equifax Canada. Survey of Financial Security 2016 and 2019 linked to credit data. Verified from the full PDF."
add("Credit visibility benchmark", "Credit invisible rate", "Immigrants in Canada less than 2 years", "2016 and 2019 pooled", 14.8, "percent", TWEEDLE, "Abstract and Table 1")
add("Credit visibility benchmark", "Credit invisible rate", "Canadian-born families", "2016 and 2019 pooled", 7.5, "percent", TWEEDLE, "Abstract and Table 1")
add("Credit visibility benchmark", "Credit invisible rate", "All immigrant families", "2016 and 2019 pooled", 6.4, "percent", TWEEDLE, "Main text")
add("Credit visibility benchmark", "Adjusted visibility difference, immigrants 2 to 4 years vs comparable Canadian-born", "Immigrants, 2 to 4 years in Canada", "2016 and 2019 pooled", 3.15, "percentage points more visible", TWEEDLE, "Abstract and Table 9 marginal effects")
add("Credit visibility benchmark", "Main source of newcomer visibility", "New immigrants", "2016 and 2019 pooled", 0, "qualitative: credit cards, not mortgages, vehicle or student loans", TWEEDLE, "Abstract and product results")

GIG = "Hardy (2024), Defining and measuring the gig economy using survey data, Statistics Canada, Catalogue 75-004-M2024001. Labour Force Survey supplements, 2022 and 2023. Age 15 to 69."
add("Gig economy measurement", "Persons with a main job with gig work characteristics", "All workers", "Q4 2022 average", 871000, "persons", GIG, "Highlights")
add("Gig economy measurement", "of which self-employed", "Self-employed gig workers", "Q4 2022 average", 624000, "persons", GIG, "Highlights")
add("Gig economy measurement", "of which employees", "Employee gig workers", "Q4 2022 average", 247000, "persons", GIG, "Highlights")
add("Gig economy measurement", "Persons who did gig work at some point in previous 12 months", "All", "Q4 2022", 1500000, "persons (about)", GIG, "Highlights")
add("Gig economy measurement", "Digital platform employment, narrow definition (platform pays directly)", "All", "12 months ending Dec 2023", 468000, "persons", GIG, "Highlights")
add("Gig economy measurement", "Digital platform employment, broad definition", "All", "12 months ending Dec 2023", 927000, "persons", GIG, "Main text")
add("Gig economy measurement", "Platform work as main job in reference week", "All", "Dec 2023", 79000, "persons", GIG, "Main text")
add("Gig economy measurement", "Ride-hailing and delivery platform workers", "All", "12 months ending Dec 2023", 365000, "persons", GIG, "Labour Force Survey December 2023 highlights, as reported from Statistics Canada")
add("Gig economy measurement", "Share of ride-hailing and delivery platform workers who are landed immigrants", "Landed immigrants", "2023", 57.5, "percent", GIG, "Labour Force Survey December 2023 highlights, as reported from Statistics Canada")

EQ4 = "Equifax Canada (2026), Market Pulse Quarterly Consumer Credit Trends and Insights, Q4 2025, released 24 February 2026. Published aggregates from the full press release."
add("Equifax Market Pulse", "Total consumer debt", "Canada", "Q4 2025", 2.65, "trillion dollars", EQ4, "Headline")
add("Equifax Market Pulse", "Average non-mortgage debt per consumer", "Canada", "Q4 2025", 22377, "dollars", EQ4, "Age group table, Canada row")
add("Equifax Market Pulse", "90+ day non-mortgage balance delinquency rate", "Canada", "Q4 2025", 1.73, "percent", EQ4, "Headline")
add("Equifax Market Pulse", "Total mortgage debt", "Canada", "Q4 2025", 1.95, "trillion dollars", EQ4, "Main text")
for age, debt, dlq in [("18 to 25", 8832, 2.04), ("26 to 35", 17550, 2.55), ("36 to 45", 27228, 2.11),
                       ("46 to 55", 35041, 1.58), ("56 to 65", 29961, 1.25), ("65 and over", 15182, 1.16)]:
    add("Equifax Market Pulse", "Average non-mortgage debt", f"Age {age}", "Q4 2025", debt, "dollars", EQ4, "Age group analysis table")
    add("Equifax Market Pulse", "90+ day non-mortgage delinquency rate", f"Age {age}", "Q4 2025", dlq, "percent", EQ4, "Age group analysis table")
add("Equifax Market Pulse", "90+ day non-mortgage delinquency rate, highest province", "Alberta", "Q4 2025", 2.45, "percent", EQ4, "Regional text")
EQ3 = "Equifax Canada (2025), Market Pulse Quarterly Consumer Credit Trends and Insights, Q3 2025, released 26 November 2025. Published aggregates."
add("Equifax Market Pulse", "Total consumer debt", "Canada", "Q3 2025", 2.62, "trillion dollars", EQ3, "Headline")
add("Equifax Market Pulse", "Average non-mortgage debt per consumer", "Canada", "Q3 2025", 22321, "dollars", EQ3, "Headline")
add("Equifax Market Pulse", "90+ day non-mortgage balance delinquency rate", "Canada", "Q3 2025", 1.63, "percent", EQ3, "Headline")
add("Equifax Market Pulse", "Consumers who missed a credit payment", "Canada", "Q3 2025", 1450000, "persons (1.45 million)", EQ3, "Headline")
add("Equifax Market Pulse", "90+ day non-mortgage delinquency rate", "Toronto", "Q3 2025", 2.27, "percent", EQ3, "City text")

IMDB = "Statistics Canada (2021), Immigrants to Canada: Income trajectories and regions of settlement, 1987 to 2017, Catalogue 11-627-M. Longitudinal Immigration Database, 2019. Median wages in 2018 constant dollars, immigrants admitted in 1997."
traj = {1: (20800, 15900, 13200), 2: (24800, 18600, 16800), 3: (27900, 20600, 18900),
        4: (29300, 21200, 19700), 5: (29600, 21900, 20500), 6: (29700, 22400, 21000),
        7: (30700, 23600, 21500), 8: (31700, 24400, 23100), 9: (33100, 26000, 24100),
        10: (35100, 28000, 25400), 11: (36300, 29100, 26500), 12: (37200, 29000, 26200),
        13: (37900, 30500, 27400), 14: (38600, 31400, 28200), 15: (39700, 32600, 29700),
        16: (41400, 33300, 30900), 17: (42600, 34000, 31900), 18: (43900, 35000, 33700),
        19: (45500, 36000, 35000), 20: (47800, 37100, 36800), 21: (49700, 38400, 38400)}
for yrs, (eco, fam, ref) in traj.items():
    add("Immigrant wage trajectories (IMDB)", "Median wage by years since admission, 1997 cohort", "Economic immigrants", f"Year {yrs}", eco, "dollars (2018)", IMDB, "Table: median wages of immigrants admitted in 1997")
    add("Immigrant wage trajectories (IMDB)", "Median wage by years since admission, 1997 cohort", "Family sponsored immigrants", f"Year {yrs}", fam, "dollars (2018)", IMDB, "Table: median wages of immigrants admitted in 1997")
    add("Immigrant wage trajectories (IMDB)", "Median wage by years since admission, 1997 cohort", "Refugees", f"Year {yrs}", ref, "dollars (2018)", IMDB, "Table: median wages of immigrants admitted in 1997")
for yr, eco, fam, ref in [(1987, 27900, 19000, 19000), (1997, 20800, 15900, 13200),
                          (2007, 24000, 18800, 15700), (2017, 35100, 24000, 18300)]:
    add("Immigrant wage trajectories (IMDB)", "Median entry wage, one year after admission", "Economic immigrants", str(yr), eco, "dollars (2018)", IMDB, "Table: median entry wages by admission year")
    add("Immigrant wage trajectories (IMDB)", "Median entry wage, one year after admission", "Family sponsored immigrants", str(yr), fam, "dollars (2018)", IMDB, "Table: median entry wages by admission year")
    add("Immigrant wage trajectories (IMDB)", "Median entry wage, one year after admission", "Refugees", str(yr), ref, "dollars (2018)", IMDB, "Table: median entry wages by admission year")

df = pd.DataFrame(rows)
df.to_csv(os.path.join(CLEAN, "sourced_aggregates.csv"), index=False)
print(f"Wrote {len(df)} sourced aggregate rows")
print(df.groupby("Dataset").size())
