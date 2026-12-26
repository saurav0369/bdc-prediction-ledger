"""The front page may only show numbers that the result files hold."""
import csv, glob, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'figures'))
read = lambda p: open(os.path.join(ROOT, p), encoding='utf-8').read()
plain = lambda s: s.replace('−', '-').replace(',', '')


def test_scoreboard_page_and_table_agree():
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'docs', 'scoreboard.csv')))); page = plain(read('docs/SCOREBOARD.md'))
    assert f'{len(rows)} verdicts' in page
    for r in rows:
        value = plain(r['result'])
        if value.startswith('+0.000') or r['claim'].startswith('LLM odds'): continue       # Brier differences are given in words on the page
        assert value in page, (r['test'], value)


def test_readme_numbers_come_from_result_files():
    files = [f for p in ('results/**/*.md', 'results/**/*.txt', 'ledger/**/*.md') for f in glob.glob(os.path.join(ROOT, p), recursive=True)]
    source = plain('\n'.join(open(f, encoding='utf-8').read() for f in files)); known = [float(x) for x in re.findall(r'(?<![\w.])\d+\.\d+', source)]
    for x in re.findall(r'(?<![\w.])0\.\d+', plain(read('README.md'))):
        places = len(x.split('.')[1])
        assert any(abs(k - float(x)) <= 0.5 * 10 ** -places + 1e-9 for k in known), x


def test_figure_matches_the_data():
    import figure1
    for theme in ('light', 'dark'):
        assert re.search(r'<desc id="d">(.*?)</desc>', read(f'figures/figure1-{theme}.svg'), re.S).group(1) == figure1.describe()
    n = figure1.numbers(); caption = read('README.md')
    for words in (f"the {n['loans']} loans tested", f"the {n['healthy']} loans still marked", f"Of the {n['fell']} loans in blue", f"{n['not_drawn']} loans without two consecutive quarters", f"{n['above']} run off the top"):
        assert words in caption, words


def test_readme_counts_match_the_scoreboard():
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'docs', 'scoreboard.csv')))); table = read('README.md')
    column = lambda verdict: 0 if verdict in ('pass', 'shown', 'pass, not blind') else 1 if verdict == 'no difference' else 2
    for claim in dict.fromkeys(r['claim'] for r in rows):
        want = [0, 0, 0]
        for r in rows: want[column(r['verdict'])] += r['claim'] == claim
        got = [int(x.strip() or 0) for x in re.search(r'^\| ' + re.escape(claim) + r' \|(.*?)\|(.*?)\|(.*?)\|$', table, re.M).groups()]
        assert got == want, claim


def test_readme_seal_counts_match_the_manifests():
    import json
    for path in ('ledger_round1_manifest.json', 'round1c_full/manifest.json', 'round2/manifest.json', 'round3/manifest.json'):
        assert f"{json.loads(read('ledger/' + path))['rows']:,}" in read('README.md'), path
