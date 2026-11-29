"""
Milestone 3: labels, features and the non-LLM contestants.

Input: the loan-by-quarter panel from bdc_audit.py (one row per BDC holding per quarter),
optionally with a 'nonaccrual' 0/1 column if the audit finds non-accrual data.

Unit of prediction: one borrower in one quarter t, using only information up to t.
Labels:
  event_1q: a hard event in quarter t+1
  event_4q: a hard event in any of quarters t+1 .. t+4
Hard event (configurable): non-accrual if available, otherwise the borrower's
lowest mark across lenders falls below EVENT_MARK (default 50% of cost).
At-risk set: rows where the borrower is already in the event state at t are dropped,
so contestants predict new events only.

Contestants here: base rate (by industry), logistic regression, gradient boosting,
and an adapter that runs the borrower world model on the same rows.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

EVENT_MARK = 0.5
# Deep-markdown label (added 2026-11-28, fixed before any 2026 result was seen):
# a borrower with average mark >= MD_LEVEL moves below MD_LEVEL with a one-quarter
# drop of at least MD_DROP. Uses only numeric fair value / cost, so it is unaffected
# by the 2026 change in non-accrual footnote tagging.
MD_LEVEL = 0.70
MD_DROP = 0.10
NUM_FEATURES = ["mark_mean", "mark_min", "mark_max", "mark_gap", "n_lenders",
                "d_mark_mean", "d2_mark_mean", "rate", "spread", "years_to_maturity"]


# ---------------------------------------------------------------- dataset

def borrower_quarters(panel, event_mark=EVENT_MARK, event_source="either"):
    """event_source: 'marks' (lowest lender mark below event_mark), 'nonaccrual'
    (borrower-level flag), or 'either'. A borrower-level event is the fair primary
    label: a marks-defined label contains the lowest lender's own bias."""
    p = panel.dropna(subset=["borrower_key", "quarter", "fv_to_cost"]).copy()
    p["fv_to_cost"] = p["fv_to_cost"].clip(0, 1.5)
    agg = {"fv_to_cost": ["mean", "min", "max"], "cik": "nunique"}
    for c in ("rate", "spread"):
        if c in p.columns:
            agg[c] = "mean"
    if "nonaccrual" in p.columns:
        agg["nonaccrual"] = "max"
    g = p.groupby(["borrower_key", "quarter"]).agg(agg)
    g.columns = ["_".join(c).strip("_") for c in g.columns]
    g = g.rename(columns={"fv_to_cost_mean": "mark_mean", "fv_to_cost_min": "mark_min",
                          "fv_to_cost_max": "mark_max", "cik_nunique": "n_lenders",
                          "rate_mean": "rate", "spread_mean": "spread",
                          "nonaccrual_max": "nonaccrual"}).reset_index()
    first = p.groupby("borrower_key")[["industry"]].first() if "industry" in p.columns else None
    if first is not None:
        g = g.merge(first, on="borrower_key", how="left")
    if "maturity" in p.columns:
        raw = p["maturity"].astype(str).str.strip()
        mat = pd.to_datetime(raw, format="%Y%m%d", errors="coerce")
        mat = mat.fillna(pd.to_datetime(raw.where(mat.isna()), errors="coerce", format="mixed"))
        p["_ytm"] = (mat - pd.PeriodIndex(p["quarter"], freq="Q").end_time).dt.days / 365.25
        g = g.merge(p.groupby(["borrower_key", "quarter"])["_ytm"].mean().rename("years_to_maturity"),
                    on=["borrower_key", "quarter"], how="left")
    g["mark_gap"] = g["mark_max"] - g["mark_min"]

    # Event state each quarter.
    by_marks = (g["mark_min"] < event_mark).astype(int)
    has_na = "nonaccrual" in g.columns
    by_na = g["nonaccrual"].fillna(0).astype(int) if has_na else pd.Series(0, index=g.index)
    # mark change this quarter, computed on the grid later; placeholder here
    if event_source == "nonaccrual_drop":
        if not has_na:
            raise ValueError("needs a 'nonaccrual' column")
        g = g.sort_values(["borrower_key", "quarter"])
        dm = g.groupby("borrower_key")["mark_mean"].diff()
        # A new flag counts only when the borrower's mark also fell >= 3 points that
        # quarter; this drops loans that were merely tagged for the first time.
        g["in_event"] = (by_na.loc[g.index].astype(bool) & (dm <= -0.03)).astype(int)
        g["_flagged"] = by_na.loc[g.index]
    elif event_source == "markdown":
        g = g.sort_values(["borrower_key", "quarter"])
        dm = g.groupby("borrower_key")["mark_mean"].diff()
        state = (g["mark_mean"] < MD_LEVEL).astype(int)
        g["in_event"] = ((state == 1) & (dm <= -MD_DROP)).astype(int)
        g["_flagged"] = state  # at-risk set: borrowers still at or above MD_LEVEL
    elif event_source == "marks":
        g["in_event"] = by_marks
    elif event_source == "nonaccrual":
        if not has_na:
            raise ValueError("event_source='nonaccrual' needs a 'nonaccrual' column in the panel")
        g["in_event"] = by_na
    else:
        g["in_event"] = np.maximum(by_marks, by_na)

    # Align on a full quarter grid so "next quarter" means the calendar next quarter.
    g["qi"] = pd.PeriodIndex(g["quarter"], freq="Q").astype("int64")
    g = g.sort_values(["borrower_key", "qi"])
    ev = g.set_index(["borrower_key", "qi"])["in_event"]
    def future(k):
        return ev.reindex(list(zip(g["borrower_key"], g["qi"] + k))).to_numpy()
    f = np.column_stack([future(k) for k in range(1, 5)])
    g["event_1q"] = f[:, 0]
    g["event_4q"] = np.where(np.isnan(f).all(axis=1), np.nan, np.nanmax(np.nan_to_num(f, nan=-1), axis=1))
    g.loc[g["event_4q"] < 0, "event_4q"] = np.nan

    # Momentum features from the borrower's own history (information up to t only).
    by = g.groupby("borrower_key")["mark_mean"]
    g["d_mark_mean"] = by.diff().fillna(0)
    g["d2_mark_mean"] = g.groupby("borrower_key")["d_mark_mean"].diff().fillna(0)

    # At-risk set: not already in the event state.
    if "_flagged" in g.columns:
        g = g[(g["in_event"] == 0) & (g["_flagged"] == 0)].drop(columns="_flagged").copy()
    else:
        g = g[g["in_event"] == 0].copy()
    for c in NUM_FEATURES:
        if c not in g.columns:
            g[c] = np.nan
    return g.reset_index(drop=True)


def time_split(df, test_from, horizon=1):
    """Train on rows whose label window (t+1 .. t+horizon) ends before test_from,
    so no outcome from the test period leaks into training."""
    qi_test = pd.Period(test_from, freq="Q").ordinal
    tr = df[df["qi"] + horizon < qi_test]
    te = df[df["qi"] >= qi_test]
    return tr, te


# ---------------------------------------------------------------- contestants

def usable_features(train):
    """Features with at least two distinct non-missing values in training.
    Empty or constant columns are dropped (e.g. a field the SEC data lacks)."""
    return [c for c in NUM_FEATURES if train[c].dropna().nunique() >= 2]


def _xy(df, target, feats):
    d = df.dropna(subset=[target])
    return d, d[feats].to_numpy(dtype=float), d[target].to_numpy(dtype=int)


def base_rate(train, test, target):
    tr = train.dropna(subset=[target])
    overall = tr[target].mean()
    if "industry" in tr.columns:
        by = tr.groupby("industry")[target].agg(["mean", "size"])
        # Shrink small industries toward the overall rate.
        rate = (by["mean"] * by["size"] + overall * 20) / (by["size"] + 20)
        return test["industry"].map(rate).fillna(overall).to_numpy()
    return np.full(len(test), overall)


def logistic(train, test, target):
    feats = usable_features(train)
    _, X, y = _xy(train, target, feats)
    med = np.nanmedian(X, axis=0); med = np.where(np.isnan(med), 0, med)
    fill = lambda A: np.where(np.isnan(A), med, A)
    m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)).fit(fill(X), y)
    return m.predict_proba(fill(test[feats].to_numpy(dtype=float)))[:, 1]


def boosting(train, test, target):
    feats = usable_features(train)
    _, X, y = _xy(train, target, feats)
    # Rare-event defaults fixed before any real data is seen: shallow trees, large leaves.
    m = HistGradientBoostingClassifier(max_iter=150, learning_rate=0.03, max_leaf_nodes=8,
                                       min_samples_leaf=50, l2_regularization=1.0,
                                       random_state=0).fit(X, y)
    return m.predict_proba(test[feats].to_numpy(dtype=float))[:, 1]


def world_model(panel, train, test, target, test_from):
    """Fit the borrower world model on marks before test_from, filter all quarters,
    then a logistic event head on the model's features."""
    from bwm import BorrowerWorldModel, to_arrays
    # Same cleaning as borrower_quarters: near-zero cost gives ratios in the thousands,
    # which inflate the estimated noise and flatten every state.
    panel = panel.dropna(subset=["fv_to_cost"]).copy()
    panel["fv_to_cost"] = panel["fv_to_cost"].clip(0, 1.5)
    Y, L, idx = to_arrays(panel)
    times = pd.PeriodIndex(idx["times"], freq="Q")
    t_cut = int((times < pd.Period(test_from, freq="Q")).sum())
    wm = BorrowerWorldModel(n_rounds=6).fit(Y[:, :t_cut], L[:, :t_cut], len(idx["lenders"]))
    feat = wm.features(wm.states(Y, L))           # [borrower, time, 4]
    _f = feat.reshape(-1, feat.shape[2])
    print("world-model feature std (forecast, sd, d_health, jump):", np.nanstd(_f, axis=0).round(4))
    b_pos = {b: i for i, b in enumerate(idx["borrowers"])}
    t_pos = {str(t): i for i, t in enumerate(times)}

    def lookup(df):
        out = np.full((len(df), feat.shape[2]), np.nan)
        for r, (b, q) in enumerate(zip(df["borrower_key"], df["quarter"])):
            i, j = b_pos.get(b), t_pos.get(str(q))
            if i is not None and j is not None:
                out[r] = feat[i, j]
        return out

    tr = train.dropna(subset=[target])
    Xtr, ytr = lookup(tr), tr[target].to_numpy(dtype=int)
    ok = ~np.isnan(Xtr).any(axis=1)
    head = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(Xtr[ok], ytr[ok])
    Xte = lookup(test)
    p = np.full(len(test), np.nan)
    okt = ~np.isnan(Xte).any(axis=1)
    p[okt] = head.predict_proba(Xte[okt])[:, 1]

    # Hybrid: the regression's features plus the world model's features, one logistic head.
    feats = usable_features(train)
    def both(df, Xwm):
        X = np.column_stack([df[feats].to_numpy(dtype=float), Xwm])
        return X
    Xh_tr, Xh_te = both(tr, Xtr), both(test, Xte)
    med = np.nanmedian(Xh_tr, axis=0); med = np.where(np.isnan(med), 0, med)
    fill = lambda A: np.where(np.isnan(A), med, A)
    hyb = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000)).fit(fill(Xh_tr), ytr)
    p_h = hyb.predict_proba(fill(Xh_te))[:, 1]
    return p, p_h, wm


def run_all(panel, test_from, target="event_1q", event_source="either"):
    df = borrower_quarters(panel, event_source=event_source)
    tr, te = time_split(df, test_from, horizon=4 if target == "event_4q" else 1)
    preds = te[["borrower_key", "quarter", "qi", target]].rename(columns={target: "y"}).copy()
    preds["base_rate"] = base_rate(tr, te, target)
    preds["logistic"] = logistic(tr, te, target)
    preds["boosting"] = boosting(tr, te, target)
    preds["world_model"], preds["hybrid"], wm = world_model(panel, tr, te, target, test_from)
    return preds, wm
