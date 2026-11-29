#!/usr/bin/env python3
"""
Borrower World Model v0 (milestone 6).

Idea: each borrower has a hidden health h (roughly "what the loan is really worth,
as a fraction of cost"). Several BDCs hold the same borrower and each reports a
mark. A mark is the hidden health, plus that lender's own bias (some managers mark
optimistically), plus noise. Health evolves quarter to quarter.

    h[t+1]     = mu + phi * (h[t] - mu) + eta,     eta ~ N(0, q)     (dynamics)
    y[i,j,t]   = h[i,t] + b[j] + eps,              eps ~ N(0, r)     (lender j's mark)

The model infers each borrower's hidden health from all lenders' marks with a
Kalman filter, learns every lender's bias, and forecasts next quarter's health.
An event head turns the forecast into P(hard event next quarter).

Why this shape: BDC filings have no borrower financial statements, only loan
terms and each lender's marks. The world model's job is to see through
disagreeing, biased marks to the borrower underneath. The lender biases it learns
double as an "optimistic marker" score for each manager.

Trains on a CPU in seconds to minutes. No GPU needed.
"""

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression

LOG2PI = np.log(2 * np.pi)


# ------------------------------------------------------------------ data layout

def to_arrays(panel, y_col="fv_to_cost", borrower_col="borrower_key",
              lender_col="cik", time_col="quarter"):
    """Panel rows -> padded arrays Y[n_borrowers, T, max_lenders] and lender ids L."""
    df = panel[[borrower_col, lender_col, time_col, y_col]].dropna().copy()
    # Several tranches of one borrower at one lender in one quarter: average them.
    df = df.groupby([borrower_col, lender_col, time_col], as_index=False)[y_col].mean()
    b_codes, b_index = pd.factorize(df[borrower_col], sort=True)
    l_codes, l_index = pd.factorize(df[lender_col], sort=True)
    t_codes, t_index = pd.factorize(df[time_col], sort=True)
    df["bi"], df["li"], df["ti"] = b_codes, l_codes, t_codes
    df["k"] = df.groupby(["bi", "ti"]).cumcount()
    n, T, K = len(b_index), len(t_index), int(df["k"].max()) + 1
    Y = np.full((n, T, K), np.nan)
    L = np.full((n, T, K), -1, dtype=int)
    Y[df.bi, df.ti, df.k] = df[y_col].to_numpy()
    L[df.bi, df.ti, df.k] = df.li.to_numpy()
    return Y, L, {"borrowers": b_index, "lenders": l_index, "times": t_index}


# ------------------------------------------------------------------ Kalman filter

def _update(m, p, Y, L, b, r, t, K):
    """Sequential update of one Gaussian component with all of quarter t's marks.
    Returns updated mean, variance, per-borrower log-likelihood, and seen-mask."""
    m, p = m.copy(), p.copy()
    ll = np.zeros_like(m)
    seen = np.zeros(m.shape, dtype=bool)
    for k in range(K):
        y = Y[:, t, k]
        obs = ~np.isnan(y)
        if not obs.any():
            continue
        yk = y[obs] - b[L[obs, t, k]]
        s = p[obs] + r
        v = yk - m[obs]
        ll[obs] += -0.5 * (LOG2PI + np.log(s) + v * v / s)
        g = p[obs] / s
        m[obs] += g * v
        p[obs] *= (1 - g)
        seen |= obs
    return m, p, ll, seen


def kalman(Y, L, b, mu, phi, q, r, pj=0.0, mj=0.0, qj=0.0):
    """Vectorised jump-diffusion filter over borrowers (two-component Gaussian
    mixture on each transition, collapsed after each quarter).

    Each quarter, health either moves smoothly (variance q) or, with probability pj,
    also jumps (mean shift mj, extra variance qj): a distress shock. Returns filtered
    means/vars, one-step predicted means/vars, posterior jump probability per
    borrower-quarter, and total log-likelihood."""
    n, T, K = Y.shape
    p_stat = q / max(1 - phi ** 2, 1e-3)
    m_prev = np.full(n, mu, dtype=float)
    p_prev = np.full(n, p_stat, dtype=float)
    started = np.zeros(n, dtype=bool)
    M_f, P_f = np.full((n, T), np.nan), np.full((n, T), np.nan)
    M_p, P_p = np.full((n, T), np.nan), np.full((n, T), np.nan)
    W = np.full((n, T), np.nan)
    ll_total = 0.0
    lpj, lpn = np.log(max(pj, 1e-12)), np.log(max(1 - pj, 1e-12))
    for t in range(T):
        # Prior for quarter t. A borrower's first quarter has no transition (no jump).
        m0 = np.where(started, mu + phi * (m_prev - mu), mu)
        p0 = np.where(started, phi ** 2 * p_prev + q, p_stat)
        jump_ok = started & (pj > 0)
        m1, p1 = m0 + mj, p0 + qj
        M_p[:, t] = np.where(jump_ok, (1 - pj) * m0 + pj * m1, m0)
        P_p[:, t] = np.where(jump_ok, (1 - pj) * p0 + pj * p1
                             + pj * (1 - pj) * mj ** 2, p0)

        a0, v0, l0, seen = _update(m0, p0, Y, L, b, r, t, K)
        if pj > 0:
            a1, v1, l1, _ = _update(m1, p1, Y, L, b, r, t, K)
            la = lpn + l0
            lb = lpj + l1
            mx = np.maximum(la, lb)
            lse = mx + np.log(np.exp(la - mx) + np.exp(lb - mx))
            w1 = np.where(jump_ok, np.exp(lb - lse), 0.0)
            ll_t = np.where(jump_ok, lse, l0)
        else:
            a1, v1, w1, ll_t = a0, v0, np.zeros(n), l0
        ll_total += float(ll_t[seen].sum())

        w0 = 1 - w1
        m = w0 * a0 + w1 * a1
        p = w0 * (v0 + (a0 - m) ** 2) + w1 * (v1 + (a1 - m) ** 2)
        started |= seen
        M_f[:, t] = np.where(started, m, np.nan)
        P_f[:, t] = np.where(started, p, np.nan)
        W[:, t] = np.where(seen, w1, np.nan)
        m_prev = np.where(started, m, m_prev)
        p_prev = np.where(started, p, p_prev)
    return M_f, P_f, M_p, P_p, W, ll_total


def _unpack(theta):
    mu, a, lq, lr, lpj, mj, lqj = theta
    return (mu, np.tanh(a), np.exp(lq), np.exp(lr),
            1 / (1 + np.exp(-lpj)), mj, np.exp(lqj))


# ------------------------------------------------------------------ model

class BorrowerWorldModel:
    def __init__(self, n_rounds=6, verbose=False):
        self.n_rounds = n_rounds
        self.verbose = verbose

    def fit(self, Y, L, n_lenders):
        """Alternate: (1) dynamics and noise by maximum likelihood given lender biases,
        (2) lender biases from one-step-ahead residuals. Biases are centred to mean zero
        so they are identified relative to the average lender."""
        b = np.zeros(n_lenders)
        y_all = Y[~np.isnan(Y)]
        theta = np.array([np.median(y_all), np.arctanh(0.9), np.log(0.02 ** 2), np.log(0.03 ** 2),
                          np.log(0.02 / 0.98), -0.15, np.log(0.08 ** 2)])
        for rnd in range(self.n_rounds):
            nll = lambda th: -kalman(Y, L, b, *_unpack(th))[5]
            res = minimize(nll, theta, method="Nelder-Mead",
                           options={"maxiter": 1500, "xatol": 1e-4, "fatol": 1e-3})
            theta = res.x
            params = _unpack(theta)
            M_p = kalman(Y, L, b, *params)[2]
            # Raw mark minus the borrower's predicted health = lender bias + noise.
            resid = Y - M_p[:, :, None]
            mask = ~np.isnan(resid)
            sums = np.bincount(L[mask], weights=resid[mask], minlength=n_lenders)
            cnts = np.bincount(L[mask], minlength=n_lenders)
            b_new = np.where(cnts > 0, sums / np.maximum(cnts, 1), 0.0)
            # Shrink thinly observed lenders toward zero.
            b_new *= cnts / (cnts + 5.0)
            b = b_new - np.average(b_new, weights=np.maximum(cnts, 1))
            if self.verbose:
                mu, phi, q, r, pj, mj, qj = params
                print(f"round {rnd}: nll={res.fun:.1f} mu={mu:.3f} phi={phi:.3f} sd_q={np.sqrt(q):.4f} "
                      f"sd_r={np.sqrt(r):.4f} p_jump={pj:.3f} jump={mj:.3f}")
        self.mu, self.phi, self.q, self.r, self.pj, self.mj, self.qj = _unpack(theta)
        self.b = b
        return self

    def states(self, Y, L):
        """Filtered health after quarter t and the forecast for quarter t+1."""
        M_f, P_f, _, _, W, _ = kalman(Y, L, self.b, self.mu, self.phi, self.q, self.r,
                                      self.pj, self.mj, self.qj)
        pj, mj = self.pj, self.mj
        fc_mean = self.mu + self.phi * (M_f - self.mu) + pj * mj
        fc_var = self.phi ** 2 * P_f + self.q + pj * self.qj + pj * (1 - pj) * mj ** 2
        return {"health": M_f, "health_var": P_f, "forecast": fc_mean,
                "forecast_var": fc_var, "jump_prob": W}

    @staticmethod
    def features(st):
        """Per borrower-quarter features for the event head (information up to t only)."""
        h, fc, sd = st["health"], st["forecast"], np.sqrt(st["forecast_var"])
        dh = np.full_like(h, np.nan)
        dh[:, 1:] = h[:, 1:] - h[:, :-1]
        dh = np.nan_to_num(dh, nan=0.0)
        w = np.nan_to_num(st["jump_prob"], nan=0.0)
        return np.stack([fc, sd, dh, w], axis=-1)


class EventHead:
    """P(hard event in quarter t+1 | features at t). Plain logistic regression,
    so all the modelling lives in the world model, not the head."""

    def fit(self, X, y):
        self.clf = LogisticRegression(C=1.0, max_iter=1000).fit(X, y)
        return self

    def predict(self, X):
        return self.clf.predict_proba(X)[:, 1]


# ------------------------------------------------------------------ helpers

def stack_xy(feat, E, t_from, t_to):
    """Rows (borrower, t) with t in [t_from, t_to), label = event in t+1."""
    X, y = [], []
    for t in range(t_from, t_to):
        f = feat[:, t, :]
        lab = E[:, t + 1]
        ok = ~np.isnan(f).any(axis=1) & ~np.isnan(lab)
        X.append(f[ok]); y.append(lab[ok])
    return np.concatenate(X), np.concatenate(y).astype(int)


def brier(p, y):
    return float(np.mean((p - y) ** 2))
