# Reproducing the results

## In a minute, with no data download

```bash
pip install -r requirements.txt pytest
python verify.py                                  # seals, hashes and Bitcoin timestamps
pytest -q tests                                   # every number shown matches its result file
python results/fair_control/no_training_rule.py   # the control with no training, from the saved LLM answers
python paper/make_figures.py                      # the paper's figures
python figures/figure1.py                         # the README figure (Latin Modern, which comes with TeX)
```

## From the SEC filings

Each notebook in [`notebooks/`](../notebooks/) is self-contained: it embeds the code from `src/` and checks the files against md5 hashes before running. To run one, open it on Kaggle with **Internet on** and choose **Save & Run All**. The SEC requires a contact line for downloads, so set `USER_AGENT` to your own name and email in the first cell.

| Notebook | What it does | Runtime |
|---|---|---|
| `01_llm_pilot.ipynb` | Data models vs Qwen2.5-7B single analyst and committee; base-rate intervention | About 70 min on a T4 |
| `02_holdout_2026_and_ledger.ipynb` | 2026 holdout on all holdings; seals ledger round 1 | About 1.5 h on CPU |
| `03_debt_only_check.ipynb` | The same holdout on debt only, debt with coupon, and equity | About 1.5 h on CPU |
| `04_lender_marking.ipynb` | Lender deviation on shared loans, persistence, disagreement as a signal | About 30 min on CPU |
| `05_trivial_baselines.ipynb` | Boosting vs no-model rankings (current mark, lowest mark, change, disagreement) | About 30 min on CPU |
| `06_importance_and_checks.ipynb` | Feature importance; boosting vs lowest-lender ranking; persistence excluding same-manager peers | About 30 min on CPU |
| `07_affiliate_rerun.ipynb` | Rerun of the same-manager check with a corrected manager map (run after seeing 06) | About 15 min on CPU |
| `08_manager_and_staleness.ipynb` | Manager-level persistence and staleness, with permutation and planted-bias controls | About 25 min on CPU |
| `09_disjoint_check_R1.ipynb` | Pre-registered test R1: manager persistence on borrowers not co-held in the earlier period | About 20 min on CPU |

Later steps run on GitHub Actions with no local machine: [`.github/workflows/`](../.github/workflows/) (`llm2.yml` LLM runs via the Groq API, `shadow.yml`, `round1c.yml`, `round1c_full.yml`, `stamp_prereg.yml`). Each result folder holds its scoring script.

`01` embeds an earlier `baselines.py` (md5 `f19e6a01…`). The newer one adds only the deep-markdown label, which `01` does not use.

## Repository layout
```
src/        data pipeline (bdc_audit.py), labels and models (baselines.py, bwm.py), LLM harness (prompts.py, committee.py, llm_run.py)
notebooks/  the Kaggle runs above
ledger/     scoring rules and manifests for sealed rounds (predictions withheld until reveal)
llm2/       pre-registered LLM test: cases, labels, prompts, runner, scoring, per-case outputs
shadow/     pre-registered shadow NAV test
audit/      check of the deep-markdown events against the raw holdings (results in results/audit/)
results/    holdout tables, robustness checks, LLM results and erratum, fair control, exploratory analyses, pilot
paper/      script for the paper's figures
figures/    the README figure and the code that draws it
tests/      every number shown is held by a result file
docs/       scoreboard, results, ledger, this page
```

