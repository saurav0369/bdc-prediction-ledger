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
    files = [f for p in ('results/**/*.md', 'results/**/*.txt', 'ledger/**/*.md', 'docs/*.md') for f in glob.glob(os.path.join(ROOT, p), recursive=True)]
    source = plain('\n'.join(open(f, encoding='utf-8').read() for f in files)); known = [float(x) for x in re.findall(r'(?<![\w.])\d+\.\d+', source)]
    for x in re.findall(r'(?<![\w.])0\.\d+', plain(read('README.md'))):
        places = len(x.split('.')[1])
        assert any(abs(k - float(x)) <= 0.5 * 10 ** -places + 1e-9 for k in known), x


def test_figures_match_the_data():
    import one_loan, pairs, scoreboard, timeline
    marks, answer = one_loan.record(); s = pairs.shares(); seal = timeline.sealed(); t = scoreboard.tests()
    for theme in ('light', 'dark'):
        desc = lambda name: re.search(r'<desc id="d">(.*?)</desc>', read(f'figures/{name}-{theme}.svg'), re.S).group(1)
        assert f'{marks[-1][1]:.0f}% in 2026 Q2' in desc('one-loan') and answer['reason'] in desc('one-loan')
        for key, label in pairs.ROWS: assert f'{label}: {s[key][0]} right, {s[key][1]} same answer for both, {s[key][2]} wrong' in desc('pairs') and sum(s[key]) == 100
        for claim in t: assert claim in desc('scoreboard')
        assert f'{seal["r3"][1]:,} names' in desc('timeline')
