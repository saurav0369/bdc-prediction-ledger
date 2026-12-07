"""Ledger round 1c: forecast next-quarter mark changes, exactly as in ledger/prereg_round1c.md.

Run from the repository root:  python ledger/round1c/forecast.py
Public outputs:  ledger/round1c/backtest.md, backtest.json, manifest.json, forecasts.enc.json
Private output:  the plaintext forecasts are written only to WORKDIR and are never committed.
"""
import base64, hashlib, json, os, subprocess, sys, time
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, 'ledger', 'round1c')
USER_AGENT = os.environ.get('SEC_USER_AGENT', 'Saurav Sharma sauravsharma0369@gmail.com')
NBOOT = int(os.environ.get('NBOOT', 2000))
work = os.environ.get('WORKDIR', '/tmp/round1c_work'); os.makedirs(work, exist_ok=True)
T0 = time.time(); lg = lambda m: print(f'[{(time.time() - T0) / 60:5.1f} min] {m}', flush=True)
FEATS = ['m', 'dm1', 'dm2', 'b_mean', 'b_min', 'b_max', 'b_n', 'b_dm', 'f_dm', 'f_u90', 'rate', 'log_cost']


def load_panel():
    path = os.path.join(work, 'bdc_data', 'panel.parquet')
    if os.environ.get('TEST_PANEL'):  # synthetic panel for local code tests only
        path = None; p = pd.read_pickle(os.environ['TEST_PANEL'])
    elif not os.path.exists(path):
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'src', 'bdc_audit.py'), '--out', os.path.join(work, 'bdc_data'),
                            '--user-agent', USER_AGENT], capture_output=True, text=True, cwd=work)
        print(r.stderr[-800:]); assert r.returncode == 0, 'SEC download failed'
    if path: p = pd.read_parquet(path)
    # Debt A filter, identical to llm2/build_cases.py and shadow/shadow_nav.py
    k = p.borrower_key.fillna('')
    agg = k.str.match(r'^(total|sub total|debt investments|equity investments|warrant investments|affiliate investments|control investments|investment fund|non control non affiliate investments)') | k.str.contains('money market|cash and cash equivalents|structured finance securities')
    p = p[~agg].copy(); k = p.borrower_key.fillna('')
    eqtxt = p.investment.fillna('').str.contains(r'warrant|units|shares|common|preferred|equity|membership|partnership interest', case=False) | k.str.contains(r'warrant|units|shares|common stock|preferred|equity|partnership interest')
    return p[~p.inst_class.isin(['equity']) & ~eqtxt].copy()


def holdings(p):
    p = p[p.cost > 0].copy()
    p['rc'] = p.rate.where(p.rate.notna()) * p.cost if 'rate' in p else np.nan
    p['c_r'] = p.cost.where(p.rc.notna())
    h = p.groupby(['cik', 'borrower_key', 'quarter'], as_index=False).agg(fair_value=('fair_value', 'sum'), cost=('cost', 'sum'),
                                                                        rc=('rc', 'sum'), c_r=('c_r', 'sum'))
    h['rate'] = (h.rc / h.c_r).where(h.c_r > 0); h = h.drop(columns=['rc', 'c_r'])
    h['m'] = (h.fair_value / h.cost).clip(0, 1.5); h['log_cost'] = np.log(h.cost)
    h['qi'] = pd.PeriodIndex(h.quarter, freq='Q').asi8
    key = ['cik', 'borrower_key']
    for lag, col in [(1, 'm_l1'), (2, 'm_l2'), (-1, 'm_next')]:
        s = h[key + ['qi', 'm']].copy(); s['qi'] = s.qi + lag
        h = h.merge(s.rename(columns={'m': col}), on=key + ['qi'], how='left')
    h['dm1'] = h.m - h.m_l1; h['dm2'] = h.m_l1 - h.m_l2; h['y'] = h.m_next - h.m
    b = h.groupby(['borrower_key', 'qi']).agg(b_mean=('m', 'mean'), b_min=('m', 'min'), b_max=('m', 'max'), b_n=('m', 'size'),
                                              b_dm=('dm1', 'mean')).reset_index()
    h = h.merge(b, on=['borrower_key', 'qi'])
    h['cdm'] = h.cost * h.dm1; h['c_dm'] = h.cost.where(h.dm1.notna()); h['u90'] = h.cost * (h.m < 0.90)
    f = h.groupby(['cik', 'qi']).agg(cdm=('cdm', 'sum'), c_dm=('c_dm', 'sum'), u90=('u90', 'sum'), c=('cost', 'sum')).reset_index()
    f['f_dm'] = (f.cdm / f.c_dm).where(f.c_dm > 0); f['f_u90'] = f.u90 / f.c
    return h.drop(columns=['cdm', 'c_dm', 'u90']).merge(f[['cik', 'qi', 'f_dm', 'f_u90']], on=['cik', 'qi'])


def fit_predict(train, test):
    tr = train.dropna(subset=['y'])
    mdl = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05, max_leaf_nodes=16, min_samples_leaf=50, random_state=0)
    mdl.fit(tr[FEATS].to_numpy(float), tr.y.to_numpy(float), sample_weight=tr.cost.to_numpy(float))
    return mdl.predict(test[FEATS].to_numpy(float))


# ---------- scoring (used for the backtest now and for the sealed forecasts later) ----------
def _boot(d, stat):
    rng = np.random.default_rng(0); pos = {c: i for i, c in enumerate(d.index)}
    gi = [np.array([pos[c] for c in g.index]) for _, g in d.groupby('borrower_key')]
    v = []
    for _ in range(NBOOT):
        x = stat(d.iloc[np.concatenate([gi[i] for i in rng.integers(0, len(gi), len(gi))])])
        if np.isfinite(x): v.append(x)
    lo, hi = np.percentile(v, [2.5, 97.5]); return [float(stat(d)), float(lo), float(hi)]


def mse(d, col): return float(np.sum(d.cost * (d.y - d[col]) ** 2) / np.sum(d.cost))


def capture(d, col, k=5):
    n = max(1, int(round(len(d) * k / 100))); tot = d.loss.sum()
    return float(d.nlargest(n, col).loss.sum() / tot) if tot > 0 else np.nan


def fund_table(d):
    d = d.assign(pu=d.cost * d.pred, ru=d.cost * d.y, u90=d.cost * (d.m < 0.90))
    g = d.groupby('cik').agg(n=('m', 'size'), F=('fair_value', 'sum'), pu=('pu', 'sum'), ru=('ru', 'sum'), u90=('u90', 'sum'), c=('cost', 'sum'))
    g = g[g.n >= 20]; return pd.DataFrame({'pred': g.pu / g.F, 'real': g.ru / g.F, 'naive': -(g.u90 / g.c)})


def score(d):
    """d: scored holdings with columns y (realised dm), pred, m, dm1, cost, fair_value, cik, borrower_key."""
    d = d.dropna(subset=['y']).reset_index(drop=True).copy()
    d['b0'] = 0.0; d['b1'] = d.dm1.fillna(0.0); d['loss'] = d.cost * (-d.y).clip(lower=0)
    d['r_model'] = d.cost * (-d.pred); d['r_mark'] = -d.m; d['r_below'] = d.cost * (1 - d.m).clip(lower=0); d['r_size'] = d.cost
    out = {'n_holdings': len(d), 'n_borrowers': int(d.borrower_key.nunique()), 'markdown_usd': float(d.loss.sum())}
    out['C1_mse'] = {'model': mse(d, 'pred'), 'zero_change': mse(d, 'b0'), 'own_last_change': mse(d, 'b1')}
    out['C1_gain_vs_zero'] = _boot(d, lambda x: mse(x, 'b0') - mse(x, 'pred'))
    out['C1_gain_vs_last'] = _boot(d, lambda x: mse(x, 'b1') - mse(x, 'pred'))
    out['C1_pass'] = out['C1_gain_vs_zero'][1] > 0
    out['C2_capture_top5'] = {c: capture(d, c) for c in ['r_model', 'r_mark', 'r_below', 'r_size']}
    out['C2_diffs'] = {c: _boot(d, lambda x, c=c: capture(x, 'r_model') - capture(x, c)) for c in ['r_mark', 'r_below', 'r_size']}
    out['C2_pass'] = all(v[1] > 0 for v in out['C2_diffs'].values())
    g = fund_table(d); rng = np.random.default_rng(0); rho, dn = [], []
    for _ in range(NBOOT):
        s = g.iloc[rng.integers(0, len(g), len(g))]
        a = spearmanr(s.pred, s.real).statistic; b = spearmanr(s.naive, s.real).statistic
        if np.isfinite(a) and np.isfinite(b): rho.append(a); dn.append(a - b)
    r0 = float(spearmanr(g.pred, g.real).statistic); n0 = float(spearmanr(g.naive, g.real).statistic)
    out['C3'] = {'n_bdcs': len(g), 'rho': [r0, *map(float, np.percentile(rho, [2.5, 97.5]))], 'naive_rho': n0,
                 'rho_minus_naive': [r0 - n0, *map(float, np.percentile(dn, [2.5, 97.5]))]}
    out['C3_pass'] = r0 >= 0.30 and out['C3']['rho'][1] > 0
    return out


def report(res, title):
    f = lambda t: f'{t[0]:+.4f} [{t[1]:+.4f}, {t[2]:+.4f}]'
    L = [f'# {title}', '', f"Holdings scored: {res['n_holdings']:,} ({res['n_borrowers']:,} borrowers); realised markdown ${res['markdown_usd']:,.0f}.", '',
         f"**C1** cost-weighted MSE: model {res['C1_mse']['model']:.5f}, zero change {res['C1_mse']['zero_change']:.5f}, own last change {res['C1_mse']['own_last_change']:.5f}.",
         f"Gain vs zero change {f(res['C1_gain_vs_zero'])} -> {'PASS' if res['C1_pass'] else 'FAIL'}; gain vs own last change {f(res['C1_gain_vs_last'])}.", '',
         '**C2** share of markdown dollars in the top 5%: ' + ', '.join(f"{k[2:]} {v:.1%}" for k, v in res['C2_capture_top5'].items()) + '.',
         'Model minus: ' + '; '.join(f"{k[2:]} {f(v)}" for k, v in res['C2_diffs'].items()) + f" -> {'PASS' if res['C2_pass'] else 'FAIL'}.", '',
         f"**C3** fund-level Spearman across {res['C3']['n_bdcs']} BDCs: {f(res['C3']['rho'])} -> {'PASS' if res['C3_pass'] else 'FAIL'}; "
         f"naive share-below-90% {res['C3']['naive_rho']:+.3f}; model minus naive {f(res['C3']['rho_minus_naive'])}.", '']
    return '\n'.join(L)


def encrypt(plain: bytes, pub_path):
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    pub = serialization.load_pem_public_key(open(pub_path, 'rb').read())
    key = AESGCM.generate_key(bit_length=256); nonce = os.urandom(12)
    wrapped = pub.encrypt(key, padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
    ct = AESGCM(key).encrypt(nonce, plain, None)
    e = lambda b: base64.b64encode(b).decode()
    return {'scheme': 'RSA-OAEP-SHA256 wrapped AES-256-GCM', 'wrapped_key': e(wrapped), 'nonce': e(nonce), 'ciphertext': e(ct)}


def main():
    p = load_panel(); lg('panel loaded')
    names = p.drop_duplicates('cik').set_index('cik')['name']
    coverage = p.groupby('quarter').cik.nunique().to_dict()
    h = holdings(p); qmax = int(h.qi.max()); asof = str(pd.Period(ordinal=qmax, freq='Q'))
    lg(f'holdings {len(h):,}; as-of quarter {asof}; BDCs per quarter (last 4): {dict(list(coverage.items())[-4:])}')

    # backtest: train on pairs with t+1 <= 2025Q4, test t = 2026Q1, 2026Q2
    q = lambda s: pd.Period(s, freq='Q').ordinal
    tr = h[h.qi + 1 <= q('2025Q4')]; te = h[h.qi.isin([q('2026Q1'), q('2026Q2')])].copy()
    te['pred'] = fit_predict(tr, te)
    bt = score(te); lg('backtest scored')
    open(os.path.join(HERE, 'backtest.md'), 'w').write(report(bt, 'Round 1c backtest (descriptive, no bar): train t+1 <= 2025Q4, test t = 2026Q1-Q2') +
        '\nComputed in the same run that sealed the forecasts. Nothing was changed after seeing it (ledger/prereg_round1c.md).\n')
    json.dump(bt, open(os.path.join(HERE, 'backtest.json'), 'w'), indent=1)

    # sealed forecasts: train on all pairs with t+1 <= as-of, forecast every holding at the as-of quarter
    fc = h[h.qi == qmax].copy(); fc['pred'] = fit_predict(h[h.qi + 1 <= qmax], fc)
    fc['pred_usd'] = fc.cost * fc.pred; fc['bdc'] = fc.cik.map(names)
    out = fc[['cik', 'bdc', 'borrower_key', 'quarter', 'cost', 'fair_value', 'm', 'pred', 'pred_usd']].sort_values(['cik', 'borrower_key']).reset_index(drop=True)
    plain = out.to_csv(index=False, float_format='%.6f', lineterminator='\n').encode()
    sha = hashlib.sha256(plain).hexdigest()
    open(os.path.join(work, 'ledger_round1c.csv'), 'wb').write(plain)
    json.dump(encrypt(plain, os.path.join(HERE, 'public_key.pem')), open(os.path.join(HERE, 'forecasts.enc.json'), 'w'))
    code = {f: hashlib.sha256(open(os.path.join(ROOT, f), 'rb').read()).hexdigest()
            for f in ['ledger/round1c/forecast.py', 'ledger/prereg_round1c.md', 'ledger/round1c/public_key.pem', 'src/bdc_audit.py']}
    man = {'round': '1c', 'sealed_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'as_of_quarter': asof,
           'predicts': f'mark change from {asof} to the next quarter', 'rows': len(out), 'bdcs': int(out.cik.nunique()),
           'plaintext_sha256': sha, 'encrypted_file': 'forecasts.enc.json',
           'encrypted_sha256': hashlib.sha256(open(os.path.join(HERE, 'forecasts.enc.json'), 'rb').read()).hexdigest(),
           'bdcs_per_quarter_last4': {k: int(v) for k, v in list(coverage.items())[-4:]}, 'code_sha256': code}
    json.dump(man, open(os.path.join(HERE, 'manifest.json'), 'w'), indent=1)
    lg(f'sealed {len(out):,} forecasts for {asof}; plaintext sha256 {sha}')


if __name__ == '__main__':
    main()
