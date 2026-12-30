# Olist Marketplace | Product Analytics

**Portfolio case study · Python · Pandas · Cohort analysis · Experiment design**

Olist is a Brazilian e-commerce marketplace. This project investigates whether growth in transaction volume is accompanied by durable customer engagement, and identifies an operational opportunity to test.

![Marketplace performance dashboard](figures/marketplace_dashboard.png)

## Business question

How can the marketplace improve repeat purchasing and increase successful orders? I studied confirmed purchases through August 2018, measured engagement and GMV, explored the association between delivery performance and repeat purchasing, and prioritized three product hypotheses.

## Key findings

| Metric | Finding |
|---|---:|
| Raw orders | 99,441 |
| Confirmed orders through August 2018 | 98,201 |
| Unique confirmed buyers | 94,986 |
| Median month-1 cohort retention | 0.493% |
| Peak monthly GMV (Nov 2017) | R$1,003,862.14 |
| Peak monthly active buyers (Nov 2017) | 7,313 |
| 90-day repeat rate, on-time vs. late first delivery | 1.17% vs. 0.80% |
| Highest-ranked ICE hypothesis | Fix order processing (192) |

- Transaction volume grew during 2017, but adjacent-month retention remained below 1% throughout Feb 2017–Aug 2018.
- Low repeat purchasing is a warning signal, not sufficient evidence to reject product–market fit: category purchase frequency, contribution margin, acquisition costs and customer research are missing.
- Customers whose first observed order arrived late were less likely to place another confirmed order within 90 days of delivery. This is a descriptive association, not evidence of causation.
- Prioritize investigating and fixing order-processing cancellations; validate the potential improvement with an experiment where randomization is safe and feasible.

## Analysis

1. **Data quality:** validate keys, join orders to unique customer identities, aggregate item prices before joining, and exclude incomplete purchase months after Aug 2018.
2. **Cohorts:** track monthly repeat purchasing by first observed confirmed order. Show missing future months separately from observed zeros.
3. **Product metrics:** GMV, unique active buyers, GMV per buyer, adjacent-month retention, confirmed orders and cancellation rate.
4. **Delivery analysis:** compare 90-day repeat rates after on-time and late first deliveries under equal observation windows.
5. **Prioritization:** map estimated incremental orders to Impact scores and calculate ICE = Impact × Confidence × Ease.
6. **Experiment design:** propose target, proxy and guardrail metrics and an evaluation plan.

![Cohort analysis](figures/cohort_retention.png)

## Repository structure

```text
olist-marketplace-analytics/
├── marketplace_analysis.ipynb
├── analysis.py
├── executive_summary.md
├── requirements.txt
├── .gitignore
├── data/README.md
├── figures/
├── outputs/
└── tests/test_analysis.py
```

The notebook contains computed results and charts; the Python module is the reusable calculation layer. The CSVs under `outputs/` are aggregated results only.

## Reproduce

Python 3.10+ recommended. Obtain the three CSV files from the **Brazilian E-Commerce Public Dataset by Olist** (Kaggle) and place them in `data/` as described in [data/README.md](data/README.md). Raw records are intentionally not included; check the dataset's terms before any redistribution.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python analysis.py --data-dir data
python -m unittest discover -s tests
jupyter notebook marketplace_analysis.ipynb
```

## Scope and assumptions

- A confirmed order is delivered, or approved with an accepted operational status (approved, invoiced, processing, shipped, delivered). Canceled and unavailable orders are excluded from buyer and GMV metrics.
- GMV is total recorded item price in BRL, excluding freight. It is not platform revenue or profit. Three confirmed orders without item prices are omitted from the GMV sum, but retained in buyer/order counts.
- Monthly retention uses the previous **calendar** month, rather than the previous observed month. Months lacking activity are not bridged; the earliest sparse months are excluded from the dashboard trend comparison.
- M1 retention is the share of a first-order cohort making a confirmed order in the next calendar month. Cohort medians are unweighted and do not imply individual lifetime retention.
- ICE projections combine supplied confidence/ease scores, scenario assumptions and historical retention; actual recoverable cancellations and conversion lifts must be measured.
- The case study is adapted from an educational analysis and extended with reproducible code, new delivery analysis and portfolio documentation. No production experiment was run.

Read the [executive summary](executive_summary.md) for product recommendations.
