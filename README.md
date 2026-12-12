# Supply Chain Analytics (SYNTHETIC DEMO DATA, amounts in INR ₹, India-focused)
All sample data is fictional and randomly generated (Jan 2024 - Dec 2026). Rows dated after 2026-11-27 are labelled `SYNTHETIC_PROJECTED` (simulated, not observed). All money values are Indian Rupees; there is no currency conversion.

## Run locally
```bash
pip install -r requirements.txt        # flask, pandas, numpy, scikit-learn, openpyxl
python pipeline/build_sample_data.py   # OPTIONAL: regenerates data/sample/*.csv + .xlsx and retrains the 3 models (about 1 minute)
python backend/app.py                  # then open http://localhost:5000
```
Python 3.10+ is recommended. No Node/npm and no internet access are needed (the sample data is already included in `data/sample/`).
`python pipeline/build_preview.py` builds one self-contained HTML file (sample data embedded) for static sharing.

## Project layout
- `backend/app.py` Flask server (dashboard, sample files, `.xlsx` upload reader). `backend/static/` holds `index.html`, `style.css`, `charts.js`, `reports.js`, `locations.js` (map, state analytics, ML page), `app.js`.
- `pipeline/build_sample_data.py` generates the 10 datasets and trains the models. `data/sample/` has the CSVs, the Excel workbook and `model_metrics.json`. `powerbi/datasets/` has the same CSVs for Power BI.
- `legacy/` old React frontend, SQL Server scripts (previous data model, never run, not maintained).

## Machine learning models actually implemented (all scikit-learn, trained offline)
| Task | Algorithm | Predicts | Output column |
|---|---|---|---|
| Forecasting (regression) | `HistGradientBoostingRegressor` (Poisson loss) | weekly demand per product | `demand_forecast.csv: forecast_units` |
| Classification | `HistGradientBoostingClassifier` | stock reaches zero within 7 days | `stockout_risk.csv: stockout_probability_7d` |
| Classification | `HistGradientBoostingClassifier` | purchase order arrives late | `purchase_orders.csv: predicted_delay_probability` |
No clustering and no optimisation algorithm exists in the code. Supplier score, delay risk class, stock status, reorder quantities and alerts are fixed rules, not ML. See the **Machine Learning** page in the app (workflow, features, metrics vs baselines). The supplier-delay model does not beat its baseline; the app says so.

## Indian locations
12 warehouses in 10 states (Maharashtra: Mumbai/Pune/Nagpur, Gujarat: Ahmedabad, Karnataka: Bengaluru, Tamil Nadu: Chennai, Telangana: Hyderabad, Delhi: New Delhi, West Bengal: Kolkata, Rajasthan: Jaipur, Madhya Pradesh: Indore, Kerala: Kochi). `warehouse_inventory.csv` has `city`, `state`, `region` (zone), `latitude`, `longitude`; `shipments.csv` has `destination_state` and `destination_city`. State and Warehouse filters apply to all dashboards and reports except Demand Forecasting (forecast data has no warehouse). The **Location Analytics** page has a schematic India map (coastline only, no boundaries) and state-wise charts and tables.

## Other features
Dashboards with a global date filter, INR with Indian grouping, light/dark theme (saved), Reports (daily/weekly/monthly/yearly/custom; PDF, Excel, CSV; state-wise breakdown), data upload with validation and column mapping, sample data downloads with a data dictionary. Terms: "income" = sales revenue, "expenses" = purchase spend + transportation, "balance" = inventory value.

## Tested / not tested
Tested in headless Chromium and with pandas/openpyxl/pypdf: all 12 pages, INR, themes, date and location filters, every state and warehouse figure vs pandas, report types and PDF/Excel/CSV exports, uploads (CSV, .xlsx via Flask), bad-file handling, tablet/mobile layout.
Not tested: `.xls` uploads; browser-side `.xlsx` reading (only used without Flask; loads SheetJS from cdnjs); the hosted preview's file picker.
Limits: no login/roles (never existed); the PDF draws ₹ as a vector shape (not selectable text).
