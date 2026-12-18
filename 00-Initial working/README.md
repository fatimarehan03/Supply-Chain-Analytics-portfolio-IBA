# 00 - Initial working

`procurement-spend-analysis.ipynb`: cleans the Chenab Motors procurement practice dataset (`data/synthetic/`) and analyses spend by vendor (top 5, ABC/Pareto), month, and headline KPIs.

Run it from a clone of the repo; it finds the data file by relative path.

```
pip install -r requirements.txt
jupyter nbconvert --to notebook --execute "00-Initial working/procurement-spend-analysis.ipynb"
```

Cleaning applied before any analysis: 50 exact duplicates dropped, 120 vendor names filled from Vendor ID, 30 sign errors corrected, 120 text dates parsed with explicit per-format rules (the dashed format is month-first), and 14 PO Value outliers flagged where PO Value is more than 1.5x the received value.
