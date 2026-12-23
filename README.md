# RevenueOS

**Should a SaaS company spend more to win customers or invest in keeping them?**

[Open the dashboard](https://harshil734.github.io/revenueos/) · [Try the scenario planner](https://harshil734.github.io/revenueos/#planner) · [Excel model](https://harshil734.github.io/revenueos/RevenueOS.xlsx) · [Power BI project](https://harshil734.github.io/revenueos/RevenueOS-PowerBI.zip) · [Weekly brief](docs/weekly.md)

I built RevenueOS to follow a revenue question from individual billing records to a budget decision. The case uses 24 months of **synthetic data** for a fictional SaaS company. All dollar amounts are USD.

[![RevenueOS dashboard showing December MRR, growth, churn, and channel economics](docs/overview.png)](https://harshil734.github.io/revenueos/)

## The decision

December MRR grew **5.4%** to **$1,039,285**. New customers contributed $64,170, but the existing customer base lost $10,729 after upgrades, downgrades and cancellations. That left net revenue retention at **98.9%**.

In the [planner](https://harshil734.github.io/revenueos/#planner), choose **Cut churn 1 pp**, then **Spend 20% more**. Both presets keep prices flat. Each starts from the same December 2026 customer base.

| Scenario | Ending ARR | Change in first-year contribution |
| --- | ---: | ---: |
| Continue the trailing three-month trend | $20.06M | $0 |
| Reduce monthly churn by one percentage point | $22.00M | +$776,636 |
| Raise acquisition spend by 20% | $21.82M | +$488,552 |

**My recommendation is to test targeted onboarding.** The modeled advantage of lower churn is about $288,000. That is the most a retention program could cost in year one before the extra acquisition spend becomes preferable, assuming both scenarios deliver their modeled results.

In this simulation, customers active fewer than five days in November churned at 6.6% in December, versus 1.5% for other customers. The generator intentionally links engagement and churn. A randomized test would be needed to learn whether outreach changes retention. [Read the experiment proposal](case-study.md).

<details>
<summary>See the scenario planner</summary>

![Adjustable forecast inputs and 12 months of projected revenue](docs/planner.png)

</details>

## How it works

```mermaid
flowchart LR
  A[Python simulation] --> B[CRM, billing, usage and spend CSVs]
  B --> C[DuckDB + dbt SQL]
  C --> D[Account movements and cohorts]
  D --> E[Monthly and channel metrics]
  E --> F[Interactive website]
  E --> G[Excel and Power BI]
  D --> H[Weekly executive brief]
```

- **Data modeling.** [Python](scripts/generate.py) generates 57,116 leads and 61,144 billing records with a fixed seed. [SQL window functions](models/fct_subscriptions.sql) classify each account's change in monthly revenue.
- **Quality checks.** [dbt tests](tests) check account-month uniqueness, source totals, cohort retention and the reconciliation of every month's balances.
- **Reporting.** [Python exports](scripts/export.py) create a seven-day brief, browser data, CSVs and an Excel workbook with editable formulas. The [Power BI project](powerbi) uses embedded Power Query rows and DAX measures. Unzip it, open `RevenueOS.pbip` in Power BI Desktop and select **Refresh**. The report files were schema-checked. Desktop rendering remains unverified.
- **Delivery.** The [web app](docs/app.js) uses JavaScript and SVG with no runtime service, credentials or external data requests. Open `docs/index.html` directly to explore it offline.

## Metric guide

| Metric | Definition |
| --- | --- |
| Monthly recurring revenue (MRR) | Sum of active subscription values at month end |
| Annual recurring revenue (ARR) | Ending MRR × 12, an annualized run rate |
| Net new MRR | New business + expansion − contraction − cancelled MRR |
| Customer churn | Accounts cancelled ÷ accounts active at the start of the month |
| Net revenue retention | (Ending MRR − new business MRR) ÷ opening MRR |
| Cohort retention | Share of a signup month's customers still paying at each age |
| Customer acquisition cost (CAC) | Acquisition spend ÷ new customers, with same-month conversion |
| Estimated lifetime value | MRR per active account × 80% gross margin ÷ monthly customer churn |
| CAC payback | Acquisition spend ÷ (new MRR × 80% gross margin), in months |
| Annualized channel contribution | 12 × new MRR × 80% − acquisition spend, assuming no churn |
| Scenario contribution change | Sum of monthly incremental MRR × 80%, less incremental acquisition spend |

The forecast uses the last three complete months, so the month selector begins in March 2025. Price changes apply to existing and new business. New MRR scales linearly with spend. Each point of churn avoided preserves one point of opening MRR. The model excludes seasonality, price elasticity, capacity constraints and the cost of retention initiatives.

## Reproduce the analysis

Run from the repository root in a fresh Python 3.14 environment.

```sh
python -m pip install -r requirements.txt
python scripts/generate.py
dbt build --profiles-dir .
python scripts/export.py
python scripts/powerbi.py
```

Run the optional browser, workbook and report schema checks.

```sh
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python scripts/check.py
python scripts/validate_bi.py
```

The browser checks cover all reporting months, five viewport widths, forecast presets and the CSV download. They compare the browser forecast with the cached values in the workbook. Report schema validation downloads Microsoft JSON schemas.

Built by [Harshil Shah](https://github.com/harshil734).
