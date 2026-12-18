# 01 · Demand Forecasting

> Illustrative models built from public information and synthetic data. Not company internal data.

<a href="https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Dashboard.html"><img src="../assets/thumbs/m1-dashboard.jpg" alt="Milestone 1 forecasting dashboard: KPI tiles, weekly demand with forecast, and the method comparison" width="100%"></a>

**[▶ Open the live dashboard](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Dashboard.html)** · [Decision memo (PDF)](M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Executive_Decision_Memo.pdf) · [← Portfolio site](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/)

## Portfolio Milestone 1: Forecasting Intelligence Dashboard & Decision Story

**Folder:** [`M1-Forecasting-Nishat-Mills/`](M1-Forecasting-Nishat-Mills/) · **Live dashboard:** [open in browser](https://fatimarehan03.github.io/Supply-Chain-Analytics-portfolio-IBA/01-forecasting/M1-Forecasting-Nishat-Mills/MGT353_Forecasting_M1_FatimaRehan_NishatMills_Dashboard.html)

Commit 6,250 pairs of the Nishat Mills denim jeans SKU for the 5 October–21 December 2026 window and keep 1,900 flexible slots. Six methods (naive, seasonal naive, 4-week moving average, SES α 0.30 and 0.60, seasonal trend) were scored on one 12-week holdout. SES α 0.60 was chosen, not because it had the lowest MAPE (naive did, while badly under-forecasting volume), but because it had the smallest bias and lowest RMSE among methods tied on WAPE (17.4%). It forecasts 7,633 pairs. The same weekly data and forecast flow into Milestone 2 inventory and the capstone control tower.

## Practice exercise (in-class dataset)

[`practice-chenab-spend-forecasting.ipynb`](practice-chenab-spend-forecasting.ipynb) forecasts monthly procurement spend for the fictional **Chenab Motors** practice dataset (`data/synthetic/`) with naive and seasonal-naive methods and an MAE/MAPE holdout. It is a course exercise, not part of the Nishat Mills project. It uses PO Value as spend; the spend notebook in `00-Initial working` uses Invoice Amount, so totals differ by about PKR 3m.
