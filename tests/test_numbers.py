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
    assert re.search(r'<desc id="d">(.*?)</desc>', read('figures/figure1.svg'), re.S).group(1) == figure1.describe()
    n = figure1.numbers(); caption = read('docs/RESULTS.md')
    for words in (f"the {n['loans']} loans tested", f"the {n['healthy']} loans still marked", f"Of the {n['fell']} loans in orange", f"{n['not_drawn']} loans without two consecutive quarters", f"{n['above']} run off the top"):
        assert words in caption, words


def test_claims_table_matches_the_scoreboard():
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'docs', 'scoreboard.csv')))); table = read('docs/SCOREBOARD.md')
    column = lambda verdict: 0 if verdict in ('pass', 'shown', 'pass, not blind') else 1 if verdict == 'no difference' else 2
    for claim in dict.fromkeys(r['claim'] for r in rows):
        n = [sum(r['claim'] == claim and column(r['verdict']) == k for r in rows) for k in range(3)]
        want = ', '.join(f'{v} {word}' for v, word in zip(n, ('passed', 'no difference', 'failed')) if v)
        assert f'| {claim} | {want} |' in table, claim


def test_ledger_page_counts_match_the_manifests():
    import json
    for path in ('ledger_round1_manifest.json', 'round1c_full/manifest.json', 'round2/manifest.json', 'round3/manifest.json'):
        assert f"{json.loads(read('ledger/' + path))['rows']:,}" in read('docs/LEDGER.md'), path


def test_readme_verdict_counts():
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'docs', 'scoreboard.csv')))); n = {v: sum(r['verdict'] == v for r in rows) for v in {r['verdict'] for r in rows}}
    text = f"Of {len(rows)} tests with a bar set in advance, {n['pass'] + n['shown']} passed, {n['pass, not blind']} passed but were not blind, {n['no difference']} showed no difference and {n['fail']} failed"
    assert text in read('README.md')


def test_readme_counts_of_falls():
    import charts, spiral
    text = read('README.md'); (shown, fell, model), (part, _, committee), (_, _, analyst) = map(spiral.counts, ('model', 'committee', 'analyst'))
    for words in (f'**{model} of those {fell} falls**', f'**{analyst}, which is what guessing finds**', f'{shown} loans that still looked healthy', f'its disc has {part}',
                  f'{model} of 28 falls, the LLM committee {committee} and the single LLM {analyst}', f'{model} of the {fell} falls are inside the ring at the centre. For the LLM committee it is {committee}, spread wider. For the single LLM it is {analyst},'):
        assert words in text, words
    assert round(fell / 5) == analyst                           # what guessing would find in a fifth of the list
    for name in ('ranking', 'accuracy'):
        for theme in ('light', 'dark'): assert re.search(r'<desc id="d">(.*?)</desc>', read(f'figures/{name}-{theme}.svg'), re.S).group(1) == charts.escape(charts.describe(name))


def test_readme_sealed_round():
    import json
    text = read('README.md'); m = json.loads(read('ledger/round3/manifest.json')); assert text.count(f"{m['rows']:,} forecasts") == 2
    hashes = re.findall(r'[0-9a-f]{12}(?=…)', text); assert len(hashes) == 2 and all(any(str(v).startswith(h) for v in m.values()) for h in hashes)
