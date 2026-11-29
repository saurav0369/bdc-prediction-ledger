"""
Milestone 7: evaluation harness.

Scores every contestant on the same rows, enforces the cutoff rule, and compares
each contestant with a reference using a bootstrap clustered by borrower.

Cutoff rule: a contestant with a training cutoff (e.g. an LLM) is scored only on rows
whose outcome resolves strictly after that cutoff. Rows that fail the rule are dropped
for that contestant and the count is reported. To keep comparisons fair, the paired
comparison uses only rows that both contestants are eligible for and answered.

Metrics: Brier, log loss, AUC, calibration-in-the-large (mean prediction minus event
rate), spread of predictions (std), failure rate (missing predictions), n events.
"""
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

EPS = 1e-6


def _metrics(p, y):
    p = np.clip(p, EPS, 1 - EPS)
    out = {
        "n": int(len(y)), "events": int(y.sum()),
        "brier": float(np.mean((p - y) ** 2)),
        "log_loss": float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))),
        "calib_in_large": float(p.mean() - y.mean()),
        "pred_std": float(p.std()),
    }
    out["auc"] = float(roc_auc_score(y, p)) if 0 < y.sum() < len(y) else float("nan")
    return out


def eligible(preds, contestant, cutoffs):
    """Rows whose outcome window lies wholly after the contestant's training cutoff.
    preds['qi'] is quarter t; the outcome window starts on the first day of quarter t+1,
    so a row is eligible only if that day is after the cutoff (strict rule)."""
    cut = cutoffs.get(contestant)
    if cut is None:
        return np.ones(len(preds), dtype=bool)
    window_start = pd.PeriodIndex.from_ordinals(preds["qi"].to_numpy() + 1, freq="Q").start_time
    return np.asarray(window_start > pd.Timestamp(cut))


def score(preds, contestants, cutoffs=None, y_col="y"):
    cutoffs = cutoffs or {}
    rows = []
    for c in contestants:
        e = eligible(preds, c, cutoffs) & preds[y_col].notna().to_numpy()
        answered = e & preds[c].notna().to_numpy()
        labelled = preds[y_col].notna().to_numpy()
        r = {"contestant": c, "eligible": int(e.sum()),
             "dropped_by_cutoff": int((labelled & ~eligible(preds, c, cutoffs)).sum()),
             "failure_rate": float(1 - answered.sum() / max(e.sum(), 1))}
        if answered.sum() > 0:
            r.update(_metrics(preds.loc[answered, c].to_numpy(float), preds.loc[answered, y_col].to_numpy(int)))
        rows.append(r)
    return pd.DataFrame(rows).set_index("contestant")


def paired_bootstrap(preds, a, b, cutoffs=None, y_col="y", n_boot=2000, seed=0):
    """Brier(b) - Brier(a) with a 95% CI, resampling borrowers. Positive = a is better."""
    cutoffs = cutoffs or {}
    m = (eligible(preds, a, cutoffs) & eligible(preds, b, cutoffs)
         & preds[[a, b, y_col]].notna().all(axis=1).to_numpy())
    d = preds.loc[m]
    y = d[y_col].to_numpy(float)
    diff = (d[b].to_numpy(float) - y) ** 2 - (d[a].to_numpy(float) - y) ** 2
    ids = d["borrower_key"].to_numpy()
    uniq, inv = np.unique(ids, return_inverse=True)
    sums = np.bincount(inv, weights=diff); cnts = np.bincount(inv)
    if len(uniq) == 0:
        return {"a": a, "b": b, "n_rows": 0, "n_borrowers": 0, "brier_gain_of_a": float("nan"),
                "ci_low": float("nan"), "ci_high": float("nan"), "significant": False}
    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot)
    for i in range(n_boot):
        s = rng.integers(0, len(uniq), len(uniq))
        boots[i] = sums[s].sum() / cnts[s].sum()
    if len(uniq) == 0:
        return {"a": a, "b": b, "n_rows": 0, "n_borrowers": 0, "brier_gain_of_a": float("nan"),
                "ci_low": float("nan"), "ci_high": float("nan"), "significant": False}
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"a": a, "b": b, "n_rows": int(m.sum()), "n_borrowers": int(len(uniq)),
            "brier_gain_of_a": float(diff.mean()), "ci_low": float(lo), "ci_high": float(hi),
            "significant": bool(lo > 0 or hi < 0)}


def reliability(preds, c, y_col="y", bins=10):
    d = preds[[c, y_col]].dropna()
    q = pd.qcut(d[c], q=bins, duplicates="drop")
    return d.groupby(q, observed=True).agg(mean_pred=(c, "mean"), event_rate=(y_col, "mean"), n=(y_col, "size"))


def report(preds, contestants, reference, cutoffs=None, y_col="y"):
    s = score(preds, contestants, cutoffs, y_col)
    comps = [paired_bootstrap(preds, reference, c, cutoffs, y_col) for c in contestants if c != reference]
    lines = ["| Contestant | Rows | Events | Brier | Log loss | AUC | Calibration gap | Spread | Failures | Dropped by cutoff |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for c, r in s.iterrows():
        lines.append(f"| {c} | {r.get('n', 0):.0f} | {r.get('events', 0):.0f} | {r.get('brier', float('nan')):.5f} | "
                     f"{r.get('log_loss', float('nan')):.4f} | {r.get('auc', float('nan')):.3f} | "
                     f"{r.get('calib_in_large', float('nan')):+.4f} | {r.get('pred_std', float('nan')):.4f} | "
                     f"{r['failure_rate']:.1%} | {r['dropped_by_cutoff']} |")
    lines += ["", f"Brier gain of {reference} over each contestant (95% CI, bootstrap by borrower):", ""]
    for c in comps:
        lines.append(f"- vs {c['b']}: {c['brier_gain_of_a']:+.5f} [{c['ci_low']:+.5f}, {c['ci_high']:+.5f}]"
                     f"{' significant' if c['significant'] else ''} ({c['n_rows']} rows, {c['n_borrowers']} borrowers)")
    return s, comps, "\n".join(lines)
