"""Milestone 3-4 on real data: single LLM analyst and roleplay committee (frozen
prompts v1) on a stratified sample of the same test borrower-quarters the baselines
were scored on. Batched local generation with an open-weights model."""
import json, math, time
import numpy as np, pandas as pd
import prompts as P
from committee import parse, format_case, _member_view, prompts_hash


def build_cases(panel, rows, n_hist=6):
    """rows: DataFrame with borrower_key, quarter. Returns list of case dicts using
    only marks reported up to and including the as-of quarter."""
    p = panel.dropna(subset=["fv_to_cost"]).copy()
    p["fv_to_cost"] = p["fv_to_cost"].clip(0, 1.5)
    by_b = {b: g for b, g in p.groupby("borrower_key")}
    cases = []
    for b, q in zip(rows["borrower_key"], rows["quarter"]):
        g = by_b[b]
        g = g[g["quarter"] <= q]
        qs = sorted(g["quarter"].unique())[-n_hist:]
        g = g[g["quarter"].isin(qs)]
        last = g[g["quarter"] == q]
        marks = {}
        for lender, gl in g.groupby("name"):
            s = gl.groupby("quarter")["fv_to_cost"].mean().sort_index()
            marks[str(lender).title()[:60]] = [(k, float(v)) for k, v in s.items()]
        name_src = last["issuer"] if "issuer" in last.columns else last["investment"]
        name = name_src.dropna().astype(str)
        borrower = (name.iloc[0] if len(name) else b)[:80]
        first = lambda c: (last[c].dropna().iloc[0] if c in last.columns and last[c].notna().any() else None)
        rate, spread = first("rate"), first("spread")
        cases.append(dict(
            asof=q, borrower=borrower, industry=first("industry"),
            instrument=str(first("investment"))[:120] if first("investment") is not None else None,
            rate=float(rate) if rate is not None and float(rate) < 1 else (float(rate) / 100 if rate is not None else None),
            spread=float(spread) if spread is not None and float(spread) < 1 else (float(spread) / 100 if spread is not None else None),
            maturity=str(first("maturity")) if first("maturity") is not None else None,
            marks=marks))
    return cases


class BatchedLLM:
    def __init__(self, gen_fn, batch=16):
        self.gen, self.batch = gen_fn, batch          # gen_fn(list[(system,prompt)]) -> list[str]

    def run(self, jobs):
        out = []
        for i in range(0, len(jobs), self.batch):
            out += self.gen(jobs[i:i + self.batch])
        return out


def run_all(llm, cases, log=print):
    texts = [format_case(c) for c in cases]
    t0 = time.time()
    single = [parse(r) for r in llm.run([(P.SINGLE_SYSTEM, P.SINGLE_PROMPT.format(case=t, target=P.TARGET_TEXT)) for t in texts])]
    log(f"single done {time.time()-t0:.0f}s")
    names = list(P.COMMITTEE_MEMBERS)
    r1 = {n: [parse(r) for r in llm.run([(P.COMMITTEE_MEMBERS[n], P.MEMBER_ROUND_1.format(case=t, target=P.TARGET_TEXT)) for t in texts])] for n in names}
    log(f"round 1 done {time.time()-t0:.0f}s")
    r2 = {}
    for n in names:
        jobs = []
        for i, t in enumerate(texts):
            others = "\n".join(_member_view(m, r1[m][i]) for m in names if m != n)
            jobs.append((P.COMMITTEE_MEMBERS[n], P.MEMBER_ROUND_2.format(case=t, others=others, target=P.TARGET_TEXT)))
        r2[n] = [parse(r) for r in llm.run(jobs)]
    log(f"round 2 done {time.time()-t0:.0f}s")
    jobs = []
    for i, t in enumerate(texts):
        tr = "\n".join(_member_view(m, r2[m][i]) for m in names)
        jobs.append((P.CHAIR_SYSTEM, P.CHAIR_PROMPT.format(case=t, transcript=tr, target=P.TARGET_TEXT)))
    chair = [parse(r) for r in llm.run(jobs)]
    log(f"chair done {time.time()-t0:.0f}s")
    return single, chair, r1, r2


def auc(y, p):
    y, p = np.asarray(y), np.asarray(p, float)
    ok = ~np.isnan(p); y, p = y[ok], p[ok]
    pos, neg = p[y == 1], p[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    r = pd.Series(np.concatenate([pos, neg])).rank().to_numpy()
    return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def score(sample, cols, w):
    out = {}
    for c in cols:
        p = sample[c].to_numpy(float); y = sample["y"].to_numpy(int)
        ok = ~np.isnan(p)
        out[c] = dict(n=int(ok.sum()), failures=float(1 - ok.mean()), auc=auc(y, p),
                      brier_w=float(np.sum(w[ok] * (p[ok] - y[ok]) ** 2) / np.sum(w[ok])),
                      mean_p_w=float(np.sum(w[ok] * p[ok]) / np.sum(w[ok])))
    return pd.DataFrame(out).T


def auc_diff_ci(sample, a, b, n_boot=2000, seed=0):
    rng = np.random.default_rng(seed)
    ok = sample[[a, b]].notna().all(axis=1)
    s = sample[ok]
    groups = s.groupby("borrower_key").indices
    keys = list(groups)
    d0 = auc(s.y, s[a]) - auc(s.y, s[b])
    ds = []
    for _ in range(n_boot):
        idx = np.concatenate([groups[k] for k in rng.choice(keys, len(keys))])
        t = s.iloc[idx]
        ds.append(auc(t.y, t[a]) - auc(t.y, t[b]))
    lo, hi = np.nanpercentile(ds, [2.5, 97.5])
    return d0, lo, hi
