"""Shared code for ledger round 2 (ledger/prereg_round2.md): data, features, forecasts and the tests."""
import os, sys
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, 'src'), os.path.join(ROOT, 'ledger', 'round1c')]
import baselines as B            # noqa: E402  labels, features and models, unchanged since the 2026 holdout
import forecast as R1C           # noqa: E402  load_panel (debt-only filter) and encrypt, unchanged since round 1c

ASOF = '2026Q3'
NBOOT = int(os.environ.get('NBOOT', 2000))
MODELS = ['base_rate', 'logistic', 'boosting']
q = lambda s: pd.Period(s, freq='Q').ordinal


def fit_predict(train, test):
    out = test[['borrower_key', 'quarter', 'mark_mean', 'mark_min', 'n_lenders']].copy()
    out['base_rate'] = B.base_rate(train, test, 'event_1q')
    out['logistic'] = B.logistic(train, test, 'event_1q')
    out['boosting'] = B.boosting(train, test, 'event_1q')
    return out


def auc_table(d, cols):
    """AUC of each score with 95% percentile intervals from resampling borrowers (whole borrowers, 2,000 draws).
    All scores use the same draws, so differences between them are paired. Returns point estimates and draws."""
    y = d.y.to_numpy(float); g = pd.factorize(d.borrower_key)[0]; ng = g.max() + 1
    codes = {c: pd.factorize(d[c], sort=True)[0] for c in cols}

    def weighted(w):
        res = []
        for c in cols:
            pos = np.bincount(codes[c], w * y); neg = np.bincount(codes[c], w * (1 - y))
            tot = pos.sum() * neg.sum()
            res.append((pos * (np.cumsum(neg) - neg / 2)).sum() / tot if tot > 0 else np.nan)
        return res
    rng = np.random.default_rng(0)
    draws = np.array([weighted(np.bincount(rng.integers(0, ng, ng), minlength=ng)[g].astype(float)) for _ in range(NBOOT)])
    return dict(zip(cols, weighted(np.ones(len(d))))), {c: draws[:, i] for i, c in enumerate(cols)}


def interval(point, draws):
    draws = draws[np.isfinite(draws)]
    return [float(point), *map(float, np.percentile(draws, [2.5, 97.5]))]


def evaluate(d):
    """d: one row per borrower-quarter with y (0/1), mark_mean, mark_min and the model columns."""
    d = d.reset_index(drop=True).copy(); d['cur'] = -d.mark_mean; d['low'] = -d.mark_min
    br = lambda c: float(np.mean((d[c] - d.y) ** 2)); cols = ['boosting', 'logistic', 'cur', 'low']
    P, D = auc_table(d, cols); diff = lambda P, D, a, b: interval(P[a] - P[b], D[a] - D[b])
    h = d[d.mark_mean >= 0.90].reset_index(drop=True)
    R = {'rows': len(d), 'borrowers': int(d.borrower_key.nunique()), 'events': int(d.y.sum()), 'event_rate': float(d.y.mean()),
         'auc': {c: interval(P[c], D[c]) for c in cols},
         'brier': {c: br(c) for c in MODELS}, 'mean_prediction': {c: float(d[c].mean()) for c in MODELS},
         'minus_current_mark': diff(P, D, 'boosting', 'cur'), 'minus_lowest_mark': diff(P, D, 'boosting', 'low'),
         'healthy': {'rows': len(h), 'events': int(h.y.sum())}}
    if h.y.sum() >= 2:
        P, D = auc_table(h, ['boosting', 'cur'])
        R['healthy'].update(boosting=interval(P['boosting'], D['boosting']), cur=interval(P['cur'], D['cur']),
                            minus_current_mark=diff(P, D, 'boosting', 'cur'))
    enough = R['events'] >= 50; enough_h = R['healthy']['events'] >= 20
    R['T1'] = 'underpowered' if not enough else ('PASS' if R['auc']['boosting'][0] >= 0.75 and R['brier']['boosting'] <= R['brier']['base_rate'] else 'FAIL')
    m = R['minus_current_mark']
    R['T2'] = 'underpowered' if not enough else ('PASS' if m[0] >= 0.02 and m[1] > 0 else 'FAIL')
    R['T3'] = 'underpowered' if not enough_h else ('PASS' if R['healthy']['boosting'][1] > 0.5 else 'FAIL')
    return R


def report(R, title, bars=True):
    """Markdown summary. With bars=False the sample is descriptive and no verdict is printed."""
    f = lambda t: f'{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]'; g = lambda t: f'{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]'
    h = R['healthy']
    v = lambda t: R[t] if bars else 'no bar'
    L = [f'## {title}', '', f"{R['rows']:,} borrower-quarters, {R['events']} events ({R['event_rate']:.2%}).", '',
         '| Test | Result | Verdict |', '|---|---|---|',
         f"| T1: boosting AUC at least 0.75, Brier no worse than the base rate | AUC {f(R['auc']['boosting'])}; Brier x1e3 {R['brier']['boosting']*1e3:.2f} vs {R['brier']['base_rate']*1e3:.2f} | {v('T1')} |",
         f"| T2: boosting beats the current mark by at least 0.02, interval above 0 | {g(R['minus_current_mark'])} | {v('T2')} |"]
    if 'boosting' in h:
        L.append(f"| T3: boosting above chance on loans still marked at 90% or more ({h['events']} events) | AUC {f(h['boosting'])} | {v('T3')} |")
    else:
        L.append(f"| T3: boosting above chance on loans still marked at 90% or more | {h['events']} events | {v('T3')} |")
    L += ['', 'Reported without a bar:', '',
          f"- AUC: logistic {f(R['auc']['logistic'])}; current mark {f(R['auc']['cur'])}; lowest lender mark {f(R['auc']['low'])}.",
          f"- Boosting minus lowest lender mark: {g(R['minus_lowest_mark'])}.",
          f"- Average prediction: boosting {R['mean_prediction']['boosting']:.2%}, base rate {R['mean_prediction']['base_rate']:.2%}; realised {R['event_rate']:.2%}."]
    if 'boosting' in h:
        L.append(f"- Loans still marked at 90% or more ({h['rows']:,} rows): current mark {f(h['cur'])}; boosting minus current mark {g(h['minus_current_mark'])}.")
    return '\n'.join(L) + '\n'
