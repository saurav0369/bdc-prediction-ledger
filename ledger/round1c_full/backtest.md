# Round 1c backtest (descriptive, no bar): train t+1 <= 2025Q4, test t = 2026Q1-Q2

Holdings scored: 36,339 (13,181 borrowers); realised markdown $8,028,086,552.

**C1** cost-weighted MSE: model 0.00392, zero change 0.00426, own last change 0.00941.
Gain vs zero change +0.0003 [-0.0001, +0.0011] -> FAIL; gain vs own last change +0.0055 [+0.0015, +0.0129].

**C2** share of markdown dollars in the top 5%: model 51.6%, mark 22.9%, below 50.7%, size 47.0%.
Model minus: mark +0.2868 [+0.2223, +0.3579]; below +0.0090 [-0.0385, +0.0643]; size +0.0451 [+0.0253, +0.0764] -> FAIL.

**C3** fund-level Spearman across 119 BDCs: +0.1154 [-0.1035, +0.3111] -> FAIL; naive share-below-90% +0.201; model minus naive -0.0852 [-0.3813, +0.2010].

Computed in the same run that sealed the forecasts. Nothing was changed after seeing it (ledger/prereg_round1c.md).
