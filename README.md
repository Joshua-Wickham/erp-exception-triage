# ERP Exception Triage

A tool that triages a week of failed ERP transactions in seconds. It reads an export of error messages (failed receipts, picks, ship confirms, transfers), classifies each one by root cause with regex rules, assigns a priority and a standard fix, and writes a Pareto chart and a one-page summary for the weekly operations meeting.

At roughly **100 ERP issues a week**, the point isn't to fix each error faster. It's to see which few root causes create most of the volume and fix those upstream.

![Pareto chart](erp-exception-triage/docs/pareto.png)

> **All data is synthetic.** `erp-exception-triage/src/make_sample_data.py` writes a realistic week of 100 errors. No employer data is used.

## What it produces

| Output | Use |
|---|---|
| `reports/classified_errors.csv` | Work queue sorted by priority, with root cause, owning area, standard fix and hours open |
| `reports/pareto.png` | Which root causes drive most of the errors (cumulative %) |
| `reports/weekly_summary.md` | Totals, time to resolve, errors by area, slowest causes and open high-priority items |

Sample summary from the synthetic week: [docs/weekly_summary.md](erp-exception-triage/docs/weekly_summary.md)

## How classification works

Rules live in `erp-exception-triage/src/rules.json`, not in the code, so a new error type is one line to add:

```json
{"id": "LOCATOR_DISABLED", "pattern": "locator .* (disabled|inactive|invalid)",
 "category": "Locator setup", "area": "Warehouse", "priority": "Medium",
 "fix": "Re-enable the locator or move the transaction to the correct active locator"}
```

Anything no rule matches is marked **Unclassified / Review**, so new problems get a rule instead of being worked by hand every week.

## Run it

```bash
cd erp-exception-triage
pip install -r requirements.txt
python src/make_sample_data.py                     # data/sample_errors.csv
python src/triage.py data/sample_errors.csv --out reports
pytest
```

Input columns: `error_id, created_at, resolved_at, transaction_type, item_number, error_message`. Most ERPs (Oracle, SAP, Epicor) can export failed or interface transactions in this shape.

## Why I built it

I resolve shipping, receiving, logistics and QC transaction issues in an ERP every week. Fixing them one by one doesn't show the pattern. Classifying them does: in the sample week, three root causes account for about 60% of all errors.

**Skills:** Python (pandas, regex, dataclasses), root-cause / Pareto analysis, rule-based automation, ERP inventory and shipping workflows, automated testing.

**All project files are in the [`erp-exception-triage`](erp-exception-triage) folder.**
