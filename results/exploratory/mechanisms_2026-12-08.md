# Why the LLMs lose: exploratory analyses of the step 2 outputs (2026-12-08)

**Status: exploratory and post hoc.** None of these analyses was pre-registered; they were run after the step 2 results were known. They use only step 2 data (all 400 single-analyst cases; for committees, only the 120-case subset, never the running step 2b cases). Script: `results/exploratory/mechanisms_2026-12-08.py`; committee intervals from `results/step2/erratum_check.py` (2,000 borrower-clustered draws). Anything here that goes into the paper as a claim needs a pre-registered confirmation on new data.

## 1. The base-rate line makes the analyst repeat it
With the line "about 0.91% of loans like this one have such an event", 44% (120B) and 62% (20B) of single-analyst answers fall within 0.15 points of 0.91%; the most common answer is the stated rate itself (38% and 52% of cases). Ranking falls from 0.81 to 0.70 and 0.64. The Qwen 7B pilot showed the same pattern (AUC exactly 0.5 with the line).

## 2. Without the line, answers are coarse and far too high
Without the line, one value (0.05) is given in 57% (120B) and 75% (20B) of cases; only 15–17 distinct values appear across 400 cases. The weighted mean prediction is 6.1% and 7.3% against a realised 0.86%.

## 3. Committee gains come from averaging personas, not from debate
On the 120-case subset (AUC):

| | 120B | 20B |
|---|---|---|
| Single analyst, base-rate line | 0.709 | 0.647 |
| Single analyst, no line | 0.817 | 0.795 |
| Average of the three round-1 personas (no debate, no chair) | 0.859 | 0.824 |
| Average after the debate round | 0.845 | 0.827 |
| Chair's final answer | 0.846 | 0.823 |

Round-1 average minus chair: +0.012 [−0.032, +0.061] and +0.001 [−0.049, +0.049]. Debate round minus round 1: −0.014 [−0.057, +0.025] and +0.002 [−0.045, +0.049]. Chair minus single analyst without the line: +0.029 [−0.037, +0.098] and +0.025 [−0.032, +0.081]. So deliberation and the chair add nothing measurable, and committees do not beat an unanchored single analyst on this subset. The personas, though each given the base-rate line, do not collapse onto it (individual round-1 AUCs 0.72–0.85), and averaging three of them breaks ties (round-1 average: 0 tied event/non-event pairs, against 16–28% for the single analyst). This matches reports that multi-agent debate gains reduce to voting or ensembling (Smit et al., ICML 2024; "Debate or Vote", NeurIPS 2025; both read at abstract level only).

## 4. On healthy-looking loans the LLM gives one answer
Among loans still marked ≥ 0.90, the single analyst without the line gives 0.05 to 18 of the 28 loans that later collapse (120B; 22 of 28 for 20B), the same answer it gives 206 (264) of the 288 healthy loans that do not. Its healthy-loan AUC is 0.45–0.62 depending on model and setup; boosting's is 0.78.

## 5. Signals the LLM does not use
In the case texts, healthy loans that later collapse differ from those that do not: average gap between lenders' latest marks 7.8 vs 1.9 points; lowest lender mark 97.4% vs 99.8%; coupon 11.9% vs 8.9% (coupon parsed for 237 of 316 healthy cases, 14 events). The 120B analyst's stated reasons mention the coupon, rate or spread in 0% of healthy events and 2% of healthy non-events, and lender disagreement in 0% of either; its probabilities have Spearman correlation of about 0 with the coupon and with the lender gap among healthy loans. Its reasons instead centre on how far the mark is above 70% ("far above 70%, so a sudden drop is unlikely"). Single-feature AUCs inside healthy loans are modest (coupon 0.62; lender gap 0.52; lowest mark 0.57), so no single cue explains boosting's 0.78.

## Not claimed
That these mechanisms hold beyond these two open models; that the coupon or lender gap alone predicts collapses (small samples, modest AUCs); anything about frontier models.
