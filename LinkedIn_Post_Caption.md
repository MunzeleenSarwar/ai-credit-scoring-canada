Can a credit scoring model treat two borrowers differently, even when both are equally able to repay?

That is the question behind my new research project: Credit Scoring and Unequal Access in Canada.

The project started as a literature review on AI-driven credit scoring.
I have now turned it into a full data study.

What the project is trying to do:
Test whether new immigrants and gig workers face a disadvantage in credit scoring because of how their income and history look, not because of how they actually repay.

Data used:
Statistics Canada Labour Force Survey data on jobs and pay by years since landing.
Survey of Financial Security data on wealth and debt.
Canadian Housing Survey data on core housing need.
Longitudinal Immigration Database figures on how immigrant wages change over time.
Equifax Canada published figures on missed payments by age group.

Models used:
Regression models in Python on the real data, to measure the gaps after controls.
A simulated scoring test with 20,000 invented applicants, built to follow the real data patterns.
Logistic regression models for a traditional score, the same score without postal code, and an alternative data score using 12-month income, rent history and total work history.
Random forest and gradient boosting models as a comparison.

What the real data showed:
In 2025, employment was 78.0% for immigrants who landed five years or less earlier, and 84.9% for Canadian-born workers, age 25 to 54.
Median net worth in 2023 was $132,300 for recent immigrant families, and $293,900 for Canadian-born families of the same age.
In 2021, 14.0% of recent immigrants were in core housing need, against 6.3% of non-immigrants.

What the simulation showed:
The traditional model approved 79% of Canadian-born salaried applicants.
It approved 54% of recent immigrant salaried applicants.
It approved 66% of gig workers.
It approved only 43% of recent immigrant gig workers.
This happened even though the simulation gave every group the same rules for true ability to repay.
Removing postal code alone changed almost nothing.
The alternative data model raised approval for recent immigrant gig workers to 59%.
At the same income and the same debt level, it nearly closed the gap.
Defaults among approved borrowers stayed close to the traditional model.

What this means:
The problem is not only whether a newcomer has a credit file.
It is also which features a model uses once that file exists.
Length of Canadian history and month-to-month income variation carried the most weight in the traditional model.
Counting a full year of income, total work history and rent payments worked better for these groups in the test.

Limitations:
No public data exists on real credit decisions by Canadian banks, so no result here measures a real bank.
The scoring results come from simulated applicants, not real borrowers.
The real data is published group data, not individual records, so controls are limited.
The simulation assumes that income variation and short Canadian history do not, by themselves, mean lower ability to repay. That is the claim being tested, not a proven fact.

Conclusion:
Fair scoring is not only about removing one variable.
It is about testing approval and error rates by group, on the model actually in use.
And it is about counting forms of stability that these borrowers already have.

The full paper, data workbook and Python code are part of the project files. Happy to share more detail with anyone working on credit risk, financial inclusion or model fairness.

#CreditRisk #FinancialInclusion #DataAnalytics #MachineLearning #StatisticsCanada #Canada
