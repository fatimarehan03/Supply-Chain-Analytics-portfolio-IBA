# Milestone 1 · Forecasting Intelligence Dashboard & Decision Story

**Fatima Rehan · IBA Karachi · MGT-353 Supply Chain Analytics · Faisal Jalal**
**Nishat Mills Limited (PSX: NML)** · men's 100% cotton indigo denim jeans, straight fit, W32 × L32 (SKU NML-MJ-IND-ST-W32L32)

> Company-Calibrated Synthetic Dataset for Academic Analysis — illustrative figures, calibrated to Nishat Mills Limited's disclosed scale, not actual company records.

**Decision.** How many pairs should Nishat Mills plan to produce for wholesale orders over the next 12 weeks (5 October to 21 December 2026), and how many should it commit now versus cover with flexible cutting and sewing capacity?

## Key finding

Commit **6,250 pairs** now and reserve **1,900 flexible cutting and sewing slots**. Simple exponential smoothing (α = 0.60) forecasts **7,633 pairs** for the 12 weeks. It was picked among six methods because it had the smallest bias and lowest RMSE of those tied on WAPE (naive had the lowest MAPE but under-forecast volume). On the 12-week holdout it recorded 17.4% WAPE, a typical miss of about 120 pairs a week and −10 pairs/week bias. The empirical 12-week range is 6,391–9,084 pairs, so the flexible block covers the upside without building 20% excess on the downside. Reforecast if two weeks of bookings differ from forecast by more than 10% or the tracking signal leaves ±4.

## Start here

| Open | What it is |
|---|---|
| [Interactive dashboard](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Dashboard.html) | Past → forecast → accuracy → drivers → uncertainty → decision (works offline) |
| [Executive decision memo](MGT353_Forecasting_M1_FatimaRehan_NishatMills_Executive_Decision_Memo.pdf) | One-page recommendation, evidence, risk and trigger |
| [Decision storyboard](MGT353_Forecasting_M1_FatimaRehan_NishatMills_Decision_Storyboard.pdf) | Six frames: decision, demand pattern, model choice, drivers, risk, action |
| [Analysis notebook](MGT353_Forecasting_M1_FatimaRehan_NishatMills_Analysis.ipynb) | Executed models, error metrics, regression, holdout validation and stress tests |
| [Validation note](MGT353_Forecasting_M1_FatimaRehan_NishatMills_Validation_Note.pdf) | Holdout design, leakage check, five largest misses, hand-checked metrics |
| [Dataset](MGT353_Forecasting_M1_FatimaRehan_NishatMills_Dataset.csv) · [Dataset notes](MGT353_Forecasting_M1_FatimaRehan_NishatMills_Dataset_Notes.pdf) | 104 weekly observations, data dictionary and assumption log |
| [AI use log](MGT353_Forecasting_M1_FatimaRehan_NishatMills_AI_Use_Log.pdf) | Prompts, tools, what AI produced and what was checked or corrected |

## How it meets the brief

| Brief requirement | Where |
|---|---|
| ≥104 weekly observations with price, promo flag and depth, event, extra driver, stockout | Dataset (row 1 holds the mandatory label) |
| Demand-pattern diagnosis and descriptive statistics | Notebook §02, storyboard frame 2 |
| Common forecast origin, no leakage | Notebook §01, §03, §07 |
| Error = Actual − Forecast; MAD, MAPE, RMSE, WAPE, Bias, RSFE, Tracking Signal | Notebook §04, validation note |
| Four or more methods on one 12-week holdout (naive, seasonal naive, 4-week MA, SES α 0.30/0.60, seasonal trend) | Notebook §03–§04 |
| Multiple regression with three or more drivers, interpreted without causal overclaim | Notebook §05, storyboard frame 4 |
| Downside, upside, event and operational stress tests | Notebook §06, memo "Where it can fail" |
| Executive dashboard with zones A–H | Dashboard |
| Quantified decision with review trigger | Memo |

## Reproduce

Open the notebook in Jupyter or Colab with the CSV in the same folder, then run all cells. The CSV uses row 1 for the disclosure sentence and row 2 for field names. This forecast feeds Milestone 2 as `01_Data/m1_weekly_input.csv` and `00_BOM/m1_forecast_input.csv`.
