#!/usr/bin/env python3
"""
Milestone 2: build and audit a loan-by-quarter BDC panel from the SEC's
Business Development Company (BDC) Data Sets.

Source: https://www.sec.gov/data-research/sec-markets-data/bdc-data-sets
Coverage: XBRL filings with reporting periods on or after 1 Aug 2022.

What it does
  1. Finds and downloads every *_bdc.zip listed on the SEC page (cached).
  2. Reads the SUB, TAG, NUM, TXT tables and the SOI (schedule of investments) report.
  3. Builds one row per holding per period: BDC, borrower, instrument, fair value,
     cost, principal, rate, spread, maturity, industry, affiliation.
  4. Writes an audit report answering the milestone-2 questions:
       - how many BDCs, filings, periods and holdings
       - how many borrowers are held by two or more BDCs (needed for the world model)
       - whether non-accrual and PIK are tagged anywhere, and how often
       - how many deep markdowns exist (fallback outcome if non-accrual is untagged)

Run it on Colab or any machine with internet:
  pip install pandas requests pyarrow
  python bdc_audit.py --user-agent "Your Name your.email@example.com" --out bdc_data

The SEC requires a User-Agent with a real name and email, and allows at most
10 requests per second; the script stays well under that.
"""

import argparse
import csv
import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

LANDING = "https://www.sec.gov/data-research/sec-markets-data/bdc-data-sets"
BASE = "https://www.sec.gov/files/datastandardsinnovation/data/business-development-company-bdc-data-sets/"

# Column labels in the SOI report are human-readable and created dynamically,
# so they are matched by keywords rather than exact names.
SOI_FIELDS = {
    "investment": [["identifier"]],
    "industry": [["industry"]],
    "inv_type": [["investment type"]],
    "affiliation": [["affiliation"]],
    "fair_value": [["fair value"]],
    "cost": [["owned, cost"], ["owned at cost"], ["investment owned", "cost"]],
    "principal": [["principal"]],
    "rate": [["interest rate"]],
    "spread": [["spread"]],
    "maturity": [["maturity"]],
    "pct_net_assets": [["percentage"], ["net assets"]],
}
EXCLUDE = {
    "fair_value": ["percentage"],
    "rate": ["spread", "paid in kind", "pik"],
    "cost": ["percentage"],
}

LEGAL_SUFFIXES = r"\b(inc|incorporated|llc|l\.l\.c|lp|l\.p|ltd|limited|corp|corporation|co|company|holdings?|holdco|group|parent|intermediate|buyer|purchaser|acquisition|topco|midco|bidco|opco)\b"


def log(msg):
    print(msg, flush=True)


# ---------------------------------------------------------------- download

def list_zip_urls(session):
    r = session.get(LANDING, timeout=60)
    r.raise_for_status()
    hrefs = set(re.findall(r'href="([^"]+_bdc\.zip)"', r.text, flags=re.I))
    urls = sorted(h if h.startswith("http") else "https://www.sec.gov" + h for h in hrefs)
    if not urls:
        raise SystemExit(
            "No *_bdc.zip links found on the SEC page. The page layout may have changed: "
            "open it in a browser, download the zips into --out/zips, and rerun with --offline."
        )
    return urls


def download_all(urls, zip_dir, session):
    zip_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, url in enumerate(urls, 1):
        dest = zip_dir / url.rsplit("/", 1)[-1]
        if dest.exists() and dest.stat().st_size > 0:
            paths.append(dest)
            continue
        log(f"[{i}/{len(urls)}] downloading {dest.name}")
        r = session.get(url, timeout=300)
        if r.status_code != 200:
            log(f"  skipped: HTTP {r.status_code}")
            continue
        dest.write_bytes(r.content)
        paths.append(dest)
        time.sleep(0.5)
    return paths


# ---------------------------------------------------------------- reading

def read_tsv(zf, member, usecols=None):
    if zf.getinfo(member).file_size == 0:
        return pd.DataFrame()          # e.g. June 2026: SEC published no financial data
    with zf.open(member) as fh:
      try:
        return pd.read_csv(
            io.TextIOWrapper(fh, encoding="utf-8", errors="replace"),
            sep="\t", dtype=str, quoting=csv.QUOTE_NONE,
            on_bad_lines="skip", low_memory=False, usecols=usecols,
        )
      except pd.errors.EmptyDataError:
        return pd.DataFrame()


def find_member(names, *needles, ext=".tsv"):
    for n in names:
        low = n.lower()
        if low.endswith(ext) and all(k in low.rsplit("/", 1)[-1] for k in needles):
            return n
    return None


def load_zip(path):
    out = {}
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        # Read only the columns used later: the SOI file has ~280 columns and the full
        # set for 1M+ rows exhausts Colab's memory.
        want = {"tag": {"tag", "tlabel"}, "num": {"tag", "adsh", "segments", "footnote"}, "txt": {"tag", "value", "adsh"}}
        for key in ("tag", "num", "txt"):
            m = find_member(names, key)
            if m and "soi" not in m.lower():
                out[key] = read_tsv(zf, m, usecols=lambda c, w=want[key]: c in w)
        soi = find_member(names, "soi")
        if soi:
            out["soi"] = read_tsv(zf, soi, usecols=_soi_keep)
    return out


# ---------------------------------------------------------------- panel

# Exact standard US-GAAP labels used by the SEC's SOI report (checked against the
# real 2025Q4 file). Preferred over keyword matching, which can hit custom tags such
# as "InvestmentsIdentifier" or "Fair value of derivative".
EXACT = {
    "investment": ["Investment, Identifier Axis", "Investment, Identifier [Axis]"],
    "issuer": ["Investment, Issuer Name Axis", "Investment, Issuer Name [Axis]"],
    "industry": ["Industry Sector Axis", "Industry Sector [Axis]"],
    "inv_type": ["Investment Type Axis", "Investment Type [Axis]"],
    "affiliation": ["Investment, Issuer Affiliation Axis", "Investment, Issuer Affiliation [Axis]"],
    "fair_value": ["Investment Owned, Fair Value", "Initial fair value of Investment", "Investment Owned, at Fair Value"],
    "cost": ["Investment Owned, Cost", "Adjusted cost basis", "Investment Owned, at Cost"],
    "principal": ["Investment Owned, Balance, Principal Amount"],
    "rate": ["Investment Interest Rate"],
    "spread": ["Investment, Basis Spread, Variable Rate"],
    "maturity": ["Investment Maturity Date"],
    "pct_net_assets": ["Investment Owned, Net Assets, Percentage"],
    "perf_status": ["Financial Instrument Performance Status Axis",
                    "Financial Instrument Performance Status [Axis]"],
    "pik_rate": ["Investment, Interest Rate, Paid in Kind"],
}


META = {"adsh", "cik", "name", "ddate", "form", "filed", "period"}


def _soi_keep(col):
    """Keep metadata, the exact standard labels, and keyword fallbacks only."""
    c = col.strip()
    if c in META or any(c in names for names in EXACT.values()):
        return True
    low = c.lower()
    return any(all(p in low for p in pat) for pats in SOI_FIELDS.values() for pat in pats)


def match_columns(columns):
    lower = {c: c.lower() for c in columns}
    mapping = {}
    present = set(columns)
    for field, names in EXACT.items():
        for nm in names:
            if nm in present:
                mapping[field] = nm
                break
    for field, patterns in SOI_FIELDS.items():
        if field in mapping:
            continue
        for pat in patterns:
            hits = [
                c for c, l in lower.items()
                if all(p in l for p in pat)
                and not any(x in l for x in EXCLUDE.get(field, []))
                and c not in mapping.values()
            ]
            if hits:
                mapping[field] = sorted(hits, key=len)[0]
                break
    return mapping


def borrower_key(name):
    if not isinstance(name, str):
        return None
    s = name.lower()
    s = re.split(r",|\(|\s-\s|\s–\s", s)[0]          # drop instrument description
    s = re.sub(LEGAL_SUFFIXES, " ", s)
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s or None


CLASS_PATTERNS = [
    ("first_lien", r"first.?lien|1st.?lien|senior secured|unitranche|term loan|revolv|delayed draw"),
    ("second_lien", r"second.?lien|2nd.?lien"),
    ("subordinated", r"subordinat|mezzanine|unsecured|notes?\b"),
    ("equity", r"equity|common|preferred|warrant|units?\b|membership|llc interest|shares"),
]


def instrument_class(desc):
    """Coarse instrument class, so marks are compared like with like."""
    out = pd.Series("other", index=desc.index)
    low = desc.str.lower()
    for name, pat in reversed(CLASS_PATTERNS):   # first match in list order wins
        out = out.where(~low.str.contains(pat, regex=True), name)
    return out


def to_num(series):
    return pd.to_numeric(series.str.replace(",", "", regex=False), errors="coerce")


def _norm(x):
    return re.sub(r"[^a-z0-9]", "", str(x).lower())


def footnote_nonaccrual(num_frames):
    """(adsh, normalised member value) pairs whose numeric fact carries a non-accrual
    footnote. Segments look like 'Axis(us-gaap/2022)=Member;Axis2=Member2;'."""
    if not num_frames:
        return set()
    d = pd.concat(num_frames, ignore_index=True)
    if "footnote" not in d.columns or "segments" not in d.columns:
        return set()
    d = d[d["footnote"].fillna("").str.contains(r"non.?accru", case=False, regex=True)]
    pairs = set()
    for adsh, seg in zip(d["adsh"], d["segments"].fillna("")):
        for part in seg.split(";"):
            if "=" in part:
                v = _norm(part.split("=", 1)[1])
                if len(v) > 3:
                    pairs.add((adsh, v))
    return pairs


def build_panel(soi_frames, fn_pairs=None):
    soi = pd.concat(soi_frames, ignore_index=True, sort=False)
    soi.columns = [c.strip() for c in soi.columns]
    mapping = match_columns([c for c in soi.columns if c.lower() not in
                             {"adsh", "cik", "name", "ddate", "form", "filed", "period",
                              "url", "inlineurl", "cstm"}])
    log(f"SOI columns matched: {json.dumps(mapping, indent=2)}")
    missing = [f for f in ("investment", "fair_value", "cost") if f not in mapping]
    if missing:
        raise SystemExit(f"Could not find SOI columns for {missing}. Columns seen: {list(soi.columns)}")

    keep = ["adsh", "cik", "name", "form", "filed", "period", "ddate"]
    keep = [c for c in keep if c in soi.columns]
    # The same field can carry different labels across monthly files; coalesce all of them.
    present = set(soi.columns)
    for field, names in EXACT.items():
        alts = [n for n in names if n in present]
        if len(alts) > 1:
            col = soi[alts[0]]
            for a in alts[1:]:
                col = col.where(col.notna(), soi[a])
            soi[alts[0]] = col
            mapping[field] = alts[0]
    panel = soi[keep + list(mapping.values())].rename(columns={v: k for k, v in mapping.items()})

    # Keep current-period rows only (SOI also carries prior-period comparatives).
    if "ddate" in panel.columns and "period" in panel.columns:
        norm = lambda x: x.fillna("").astype(str).str.replace("-", "", regex=False).str.strip()
        panel = panel[norm(panel["ddate"]) == norm(panel["period"])]

    # Keep the latest filing per BDC and period (amendments supersede originals).
    panel = panel.sort_values("filed")
    latest = panel.groupby(["cik", "period"])["adsh"].transform("last")
    panel = panel[panel["adsh"] == latest]

    for f in ("fair_value", "cost", "principal", "rate", "spread", "pct_net_assets"):
        if f in panel.columns:
            panel[f] = to_num(panel[f])

    for f in ("pik_rate",):
        if f in panel.columns:
            panel[f] = to_num(panel[f])

    # Borrower: the issuer name when tagged, else the investment identifier.
    name_src = panel["investment"]
    if "issuer" in panel.columns:
        name_src = panel["issuer"].where(panel["issuer"].notna(), panel["investment"])
    panel["borrower_key"] = name_src.map(borrower_key)
    panel["fv_to_cost"] = panel["fair_value"] / panel["cost"].where(panel["cost"] > 0)

    # Non-accrual from the standard performance-status axis. A BDC that never uses the
    # axis gets NaN (unknown), not 0, so its loans are not counted as performing.
    if "perf_status" in panel.columns:
        st = panel["perf_status"].fillna("")
        flag = st.str.contains(r"non.?accru", case=False, regex=True)
        uses = panel.groupby("cik")["perf_status"].transform(lambda x: x.notna().any())
        panel["nonaccrual"] = np.where(flag, 1.0, np.where(uses, 0.0, np.nan))

    # Most BDCs flag non-accrual inside the investment description or a footnote
    # marker instead of the status axis, e.g. "First Lien Term Loan (Non-accrual)".
    desc = panel["investment"].fillna("").astype(str)
    for extra in ("issuer", "inv_type"):
        if extra in panel.columns:
            desc = desc + " | " + panel[extra].fillna("").astype(str)
    panel["nonaccrual_text"] = desc.str.contains(r"non.?accru", case=False, regex=True).astype(float)
    if "nonaccrual" in panel.columns:
        panel["nonaccrual_any"] = np.fmax(panel["nonaccrual"].fillna(0), panel["nonaccrual_text"])
    else:
        panel["nonaccrual_any"] = panel["nonaccrual_text"]
    panel["inst_class"] = instrument_class(desc)
    if fn_pairs:
        keys = list(zip(panel["adsh"], panel["investment"].map(_norm)))
        panel["nonaccrual_footnote"] = [1.0 if k in fn_pairs else 0.0 for k in keys]
        panel["nonaccrual_any"] = np.fmax(panel["nonaccrual_any"], panel["nonaccrual_footnote"])

    def _dates(x):
        x = x.astype(str).str.strip()
        d = pd.to_datetime(x, format="%Y%m%d", errors="coerce")
        return d.fillna(pd.to_datetime(x.where(d.isna()), format="%Y-%m-%d", errors="coerce"))
    panel["period"] = _dates(panel["period"])
    panel["quarter"] = panel["period"].dt.to_period("Q").astype(str)
    return panel.reset_index(drop=True)


# ---------------------------------------------------------------- audit

def tag_audit(tags, nums, txts):
    out = {}
    if tags is not None and not tags.empty:
        label_col = "tlabel" if "tlabel" in tags.columns else None
        text = tags["tag"].fillna("")
        if label_col:
            text = text + " " + tags[label_col].fillna("")
        for name, pat in {"non_accrual": r"accru", "pik": r"paid.?in.?kind|\bpik\b"}.items():
            hit_tags = sorted(set(tags.loc[text.str.contains(pat, case=False, regex=True), "tag"]))
            n_facts = int(nums["tag"].isin(hit_tags).sum()) if nums is not None and not nums.empty else 0
            out[name] = {"tags": hit_tags[:40], "n_tags": len(hit_tags), "n_numeric_facts": n_facts}
    if txts is not None and not txts.empty and "value" in txts.columns:
        out["txt_mentions_non_accrual"] = int(
            txts["value"].fillna("").str.contains(r"non-?accru", case=False, regex=True).sum()
        )
    return out


def panel_audit(panel):
    a = {}
    a["n_bdcs"] = int(panel["cik"].nunique())
    a["n_filings"] = int(panel["adsh"].nunique())
    a["period_range"] = [str(panel["period"].min().date()), str(panel["period"].max().date())]
    a["n_holding_rows"] = int(len(panel))
    a["n_borrowers"] = int(panel["borrower_key"].nunique())
    per_q = panel.groupby("quarter").agg(bdcs=("cik", "nunique"), holdings=("investment", "size"))
    a["holdings_by_quarter"] = per_q.reset_index().to_dict(orient="records")

    multi = panel.groupby(["quarter", "borrower_key"])["cik"].nunique()
    a["borrower_quarters_with_2plus_lenders"] = int((multi >= 2).sum())
    a["share_borrower_quarters_2plus_lenders"] = round(float((multi >= 2).mean()), 4)

    if "nonaccrual" in panel.columns:
        na = panel["nonaccrual"]
        a["bdcs_tagging_nonaccrual"] = int(panel.loc[na.notna(), "cik"].nunique())
        a["nonaccrual_holding_rows"] = int((na == 1).sum())
        a["nonaccrual_borrowers_since_2025"] = int(panel.loc[(na == 1) & (panel["period"] >= pd.Timestamp("2025-01-01")), "borrower_key"].nunique())
    r = panel["fv_to_cost"]
    a["rows_with_fair_value"] = int(panel["fair_value"].notna().sum())
    a["rows_with_cost"] = int(panel["cost"].notna().sum())
    a["rows_with_ratio"] = int(r.notna().sum())
    a["ratio_quantiles"] = {str(q): round(float(r.quantile(q)), 3) for q in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95)} if r.notna().any() else {}
    a["inst_class_counts"] = panel["inst_class"].value_counts().to_dict()
    na = panel["nonaccrual_any"] == 1
    since = panel["period"] >= pd.Timestamp("2025-01-01")
    a["nonaccrual_footnote_rows"] = int((panel.get("nonaccrual_footnote", pd.Series(dtype=float)) == 1).sum())
    a["nonaccrual_text_rows"] = int((panel["nonaccrual_text"] == 1).sum())
    a["nonaccrual_any_rows"] = int(na.sum())
    a["nonaccrual_any_borrowers"] = int(panel.loc[na, "borrower_key"].nunique())
    a["nonaccrual_any_borrowers_since_2025"] = int(panel.loc[na & since, "borrower_key"].nunique())
    a["nonaccrual_any_bdcs"] = int(panel.loc[na, "cik"].nunique())
    # New-event count: borrower-quarters going on non-accrual at any lender after being clean.
    bq = panel.groupby(["borrower_key", "quarter"])["nonaccrual_any"].max().reset_index().sort_values(["borrower_key", "quarter"])
    prev = bq.groupby("borrower_key")["nonaccrual_any"].shift()
    a["new_nonaccrual_events"] = int(((bq["nonaccrual_any"] == 1) & (prev == 0)).sum())
    a["new_nonaccrual_events_since_2025"] = int(((bq["nonaccrual_any"] == 1) & (prev == 0) & (bq["quarter"] >= "2025Q1")).sum())
    a["holdings_fv_below_80pct_cost"] = int((r < 0.8).sum())
    a["holdings_fv_below_50pct_cost"] = int((r < 0.5).sum())
    since25 = panel["period"] >= pd.Timestamp("2025-01-01")
    a["since_2025_fv_below_50pct_cost"] = int(((r < 0.5) & since25).sum())
    a["since_2025_borrowers_fv_below_50pct"] = int(panel.loc[(r < 0.5) & since25, "borrower_key"].nunique())

    # Dispersion of marks for the same borrower in the same quarter.
    # Like-for-like: same borrower, quarter and debt class; one mark per lender
    # (cost-weighted), plausible ratios only.
    debt = panel[panel["inst_class"].isin(["first_lien", "second_lien"]) & r.between(0, 1.5)].copy()
    debt["w"] = debt["fv_to_cost"] * debt["cost"]
    lm = debt.groupby(["quarter", "borrower_key", "inst_class", "cik"]).agg(w=("w", "sum"), c=("cost", "sum"))
    lm = (lm["w"] / lm["c"]).rename("mark").reset_index()
    g = lm.groupby(["quarter", "borrower_key", "inst_class"])["mark"]
    disp = (g.max() - g.min())[g.size() >= 2]
    a["like_for_like_groups"] = int(len(disp))
    a["median_mark_gap_same_borrower_pts"] = round(float(disp.median() * 100), 2) if len(disp) else None
    a["p90_mark_gap_pts"] = round(float(disp.quantile(0.9) * 100), 2) if len(disp) else None
    return a


def write_report(audit, out_dir):
    (out_dir / "audit.json").write_text(json.dumps(audit, indent=2, default=str))
    p = audit["panel"]
    t = audit.get("tags", {})
    lines = [
        "# BDC panel audit",
        "",
        f"- BDCs: {p['n_bdcs']}",
        f"- Filings: {p['n_filings']}",
        f"- Periods: {p['period_range'][0]} to {p['period_range'][1]}",
        f"- Holding rows: {p['n_holding_rows']:,}",
        f"- Distinct borrowers (name-normalised): {p['n_borrowers']:,}",
        f"- Borrower-quarters held by 2+ BDCs: {p['borrower_quarters_with_2plus_lenders']:,} "
        f"({p['share_borrower_quarters_2plus_lenders']:.1%})",
        f"- Median gap between highest and lowest mark on the same borrower: "
        f"{p['median_mark_gap_same_borrower_pts']} points of cost (like-for-like first/second-lien, "
        f"{p.get('like_for_like_groups', 0):,} groups; 90th pct {p.get('p90_mark_gap_pts')})",
        f"- Rows with fair value / cost / ratio: {p.get('rows_with_fair_value', 0):,} / "
        f"{p.get('rows_with_cost', 0):,} / {p.get('rows_with_ratio', 0):,}",
        f"- Fair value / cost quantiles: {p.get('ratio_quantiles')}",
        f"- Instrument classes: {p.get('inst_class_counts')}",
        "",
        "## Outcome availability",
        "",
        f"- BDCs using the non-accrual status tag: {p.get('bdcs_tagging_nonaccrual', 0)}",
        f"- Holding rows tagged non-accrual: {p.get('nonaccrual_holding_rows', 0):,}",
        f"- Borrowers tagged non-accrual since 2025: {p.get('nonaccrual_borrowers_since_2025', 0):,}",
        f"- Non-accrual from descriptions (rows / BDCs): {p.get('nonaccrual_text_rows', 0):,} / {p.get('nonaccrual_any_bdcs', 0)}",
        f"- Non-accrual from footnotes (rows matched to holdings): {p.get('nonaccrual_footnote_rows', 0):,}",
        f"- Borrowers ever non-accrual (any source): {p.get('nonaccrual_any_borrowers', 0):,} "
        f"({p.get('nonaccrual_any_borrowers_since_2025', 0):,} since 2025)",
        f"- New non-accrual events (clean quarter -> flagged): {p.get('new_nonaccrual_events', 0):,} "
        f"({p.get('new_nonaccrual_events_since_2025', 0):,} since 2025Q1)",
        f"- Non-accrual tags: {t.get('non_accrual', {}).get('n_tags', 0)} "
        f"({t.get('non_accrual', {}).get('n_numeric_facts', 0)} numeric facts)",
        f"- PIK tags: {t.get('pik', {}).get('n_tags', 0)} "
        f"({t.get('pik', {}).get('n_numeric_facts', 0)} numeric facts)",
        f"- Text facts mentioning non-accrual: {t.get('txt_mentions_non_accrual', 0)}",
        f"- Holdings marked below 80% of cost: {p['holdings_fv_below_80pct_cost']:,}",
        f"- Holdings marked below 50% of cost: {p['holdings_fv_below_50pct_cost']:,}",
        f"- Since 2025, holdings below 50% of cost: {p['since_2025_fv_below_50pct_cost']:,} "
        f"across {p['since_2025_borrowers_fv_below_50pct']:,} borrowers",
        "",
        "Decision rule from the plan: fewer than about 200 post-2025 hard events means pooling "
        "PIK switches and deep markdowns as secondary targets.",
    ]
    (out_dir / "audit.md").write_text("\n".join(lines) + "\n")
    log("\n".join(lines))


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="bdc_data", help="output folder")
    ap.add_argument("--user-agent", help='SEC-required, e.g. "Jane Doe jane@example.com"')
    ap.add_argument("--offline", action="store_true", help="use zips already in OUT/zips")
    args = ap.parse_args()

    out_dir = Path(args.out)
    zip_dir = out_dir / "zips"
    if args.offline:
        zips = sorted(zip_dir.glob("*.zip"))
    else:
        if not args.user_agent:
            sys.exit("--user-agent is required by the SEC (name and email).")
        import requests
        s = requests.Session()
        s.headers.update({"User-Agent": args.user_agent, "Accept-Encoding": "gzip, deflate"})
        zips = download_all(list_zip_urls(s), zip_dir, s)
    if not zips:
        sys.exit("No zip files to process.")

    soi_frames, tags, nums, txts, fn_num = [], [], [], [], []
    for z in zips:
        try:
            d = load_zip(z)
        except zipfile.BadZipFile:
            log(f"bad zip skipped: {z.name}")
            continue
        if "soi" in d and not d["soi"].empty:
            soi_frames.append(d["soi"])
        for key, bucket in (("tag", tags), ("num", nums), ("txt", txts)):
            if key == "num" and key in d and "footnote" in d[key].columns:
                fn_num.append(d[key][d[key]["footnote"].fillna("").str.contains(r"non.?accru", case=False, regex=True)][["adsh", "segments", "footnote"]])
                d[key] = d[key][["tag", "adsh"]]
            if key in d:
                cols = {"tag": ["tag", "tlabel"], "num": ["tag", "adsh", "segments", "footnote"], "txt": ["tag", "value", "adsh"]}[key]
                bucket.append(d[key][[c for c in cols if c in d[key].columns]])
        log(f"read {z.name}: soi rows {len(d.get('soi', []))}")

    if not soi_frames:
        sys.exit("No SOI report found in any zip. Check the zip contents.")

    fn_pairs = footnote_nonaccrual(fn_num)
    log(f"footnote non-accrual member keys: {len(fn_pairs)}")
    panel = build_panel(soi_frames, fn_pairs)
    cat = lambda xs: pd.concat(xs, ignore_index=True).drop_duplicates() if xs else None
    audit = {"panel": panel_audit(panel), "tags": tag_audit(cat(tags), cat(nums), cat(txts))}

    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        panel.to_parquet(out_dir / "panel.parquet", index=False)
        log(f"panel written: {out_dir / 'panel.parquet'}")
    except Exception:
        panel.to_csv(out_dir / "panel.csv.gz", index=False)
        log(f"panel written: {out_dir / 'panel.csv.gz'} (install pyarrow for parquet)")
    write_report(audit, out_dir)


if __name__ == "__main__":
    main()
