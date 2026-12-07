# Round 1c backtest (descriptive, no bar): train t+1 <= 2025Q4, test t = 2026Q1-Q2

Holdings scored: 18,688 (10,983 borrowers); realised markdown $5,147,949,948.

**C1** cost-weighted MSE: model 0.00515, zero change 0.00585, own last change 0.00916.
Gain vs zero change +0.0007 [-0.0000, +0.0021] -> FAIL; gain vs own last change +0.0040 [+0.0014, +0.0078].

**C2** share of markdown dollars in the top 5%: model 56.2%, mark 22.3%, below 51.9%, size 49.7%.
Model minus: mark +0.3391 [+0.2412, +0.4226]; below +0.0437 [-0.0234, +0.1179]; size +0.0650 [+0.0330, +0.0953] -> FAIL.

**C3** fund-level Spearman across 101 BDCs: +0.3473 [+0.1245, +0.5397] -> PASS; naive share-below-90% +0.159; model minus naive +0.1887 [-0.1091, +0.4773].

Computed in the same run that sealed the forecasts. Nothing was changed after seeing it (ledger/prereg_round1c.md).
