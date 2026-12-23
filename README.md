# Zippto Night Owl Analytics

An end-to-end data analytics project developed for
India AI Open – Data Analyst (Gen AI).

## Business Objective

Evaluate the profitability, customer demand and operational
performance of night delivery and measure the impact of
a free-delivery experiment.

## Technology Stack

- Python and Pandas
- SQL and DuckDB
- SciPy
- Streamlit and Plotly
- OpenRouter API

## Data Quality

- Raw records: 340,249
- Duplicates removed: 3,691
- City names corrected: 102,007
- Cleaned delivered orders: 316,981
- Unmatched refunds: 0
- Refund reconciliation difference: 0

## Business Question Answers

| Question | Answer |
|---|---|
| Q1 - Delivered orders after cleaning | 316,981 |
| Q2 - City net GMV | Bengaluru: ₹32,123,771.74; Mumbai: ₹29,164,027.49; Gurugram: ₹17,017,372.66; Hyderabad: ₹16,815,852.52 |
| Q3 - Night order share | 16.89% |
| Q4 - Day vs night AOV | ₹575.30 vs ₹475.08 |
| Q5 - On-time delivery | 66.58% vs 80.31% |
| Q6 - Contribution per order | ₹97.17 vs -₹21.52 |
| Q7 - Worst night margin per order | Hyderabad (-₹52.14) |
| Q8 - Night repeat rate | 85.72% |
| Q9 - Day vs night refund GMV rate | 1.81% vs 2.72% |
| Q10 - Duplicates removed | 3,691 |
| Q11 - Raw UTC records | 102,224 |
| Q12 - Free delivery lift | 14.85% |

Q1, Q10 and Q11 are full-dataset metrics.
Business performance analysis covers the post-launch period.

## Key Findings

- Night delivery generated a contribution loss of ₹6.32 lakh.
- Free delivery increased night orders by 14.85%.
- Estimated incremental night contribution decreased by ₹2.63 lakh.
- Bengaluru is the closest city to break-even.
- No statistically significant evidence of daytime cannibalization.

## Bonus Features

- Daytime cannibalization analysis
- Four-week demand forecast with 2.81% validation WAPE
- AI-powered business question assistant

## How to Run

Install dependencies:

    pip install -r requirements.txt

Run the analysis pipeline:

    python clean_data.py
    python analysis.py
    python experiment_analysis.py
    python cannibalization.py
    python forecast.py

Launch the dashboard:

    streamlit run app.py

## AI Configuration

Configure OPENROUTER_API_KEY in
.streamlit/secrets.toml locally.

Never commit API credentials to GitHub.

## Reports

- [CFO Memo](reports/cfo_memo.md)
- [AI Judgment Report](reports/ai_judgment.md)
- [Data Quality Audit](reports/data_quality_audit.csv)

## Author

Amit Kumar