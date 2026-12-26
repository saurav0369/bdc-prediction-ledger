"""One loan: 100% of cost for six quarters, then 26%. Everything shown is read from the repository's own files."""
import csv, json, os, re
from svg import ROOT, Canvas, both

CASE = 'c275'


def record():
    path = lambda p: os.path.join(ROOT, p); find = lambda p: next(r for r in map(json.loads, open(path(p))) if r['case_id'] == CASE)
    text = find('llm2/cases.jsonl')['text']; answer = find('llm2/out/openai__gpt-oss-120b/single.jsonl')['final']
    marks = [(q, float(m)) for q, m in re.findall(r'(\d{4}Q\d): (\d+)%', text)]; name = re.search(r'^Borrower: (.*)$', text, re.M).group(1)
    after = next(r for r in csv.DictReader(open(path('results/audit/events_rows.csv'))) if r['event_key'] == name and r['quarter'] == '2026Q2')
    return marks + [('2026Q2', 100 * float(after['fair_value']) / float(after['cost']))], answer


def draw(theme):
    marks, answer = record(); end = marks[-1][1]; quote = 'strong credit quality, making a sharp decline unlikely in the near term.'; assert quote in answer['reason']
    assert [m for _, m in marks[:-1]] == [100.0] * 6
    css = ('@keyframes on{0%,1%{stroke-dashoffset:1}20%,96%{stroke-dashoffset:0;opacity:1}99%,100%{stroke-dashoffset:0;opacity:0}}'
           '@keyframes off{0%,46%{stroke-dashoffset:1}50%,96%{stroke-dashoffset:0;opacity:1}99%,100%{stroke-dashoffset:0;opacity:0}}'
           '@keyframes say{0%,24%{opacity:0}30%,96%{opacity:1}99%,100%{opacity:0}}@keyframes end{0%,49.5%{opacity:0}52%,96%{opacity:1}99%,100%{opacity:0}}'
           + ''.join(f'@keyframes p{i}{{0%,{1 + 3.8 * i:.1f}%{{opacity:0}}{2 + 3.8 * i:.1f}%,96%{{opacity:1}}99%,100%{{opacity:0}}}}.p{i}{{animation:p{i} 16s infinite}}' for i in range(6))
           + '.on,.off{stroke-dasharray:1}.on{animation:on 16s infinite linear}.off{animation:off 16s infinite cubic-bezier(.6,0,.9,.6)}.say{animation:say 16s infinite}.end{animation:end 16s infinite}')
    c = Canvas(880, 430, theme, 'One private loan: 100% of cost for six quarters, then 26%',
               f'A line stays at 100% of cost from 2024 Q4 to 2026 Q1 and falls to {end:.0f}% in 2026 Q2. Just before the fall an LLM analyst gave a 5% risk of a deep cut and wrote: {answer["reason"]}', css)
    x = [40 + 128 * i for i in range(7)]; y = lambda v: 158 + (100 - v) * 2.45
    c.text(20, 48, 'This loan looked fine for six quarters.', 42, face='Display-Medium', track=-0.012)
    c.text(22, 86, 'One senior secured loan. Fair value, % of cost.', 20, 'soft')
    c.path(f'M8 {y(0) - 18}H872', 'faint', 1)
    for xi, (q, _) in zip(x, marks): c.text(xi, y(0) + 14, f'{q[4:]} {q[2:4]}', 19, 'soft', anchor='middle')
    c.path(f'M{x[0]} {y(100)}H{x[5]}', 'ink', 2.4, 'on', extra=' pathLength="1"'); c.path(f'M{x[5]} {y(100)}L{x[6]} {y(end):.1f}', 'mark', 3, 'off', extra=' pathLength="1"')
    for i in range(6): c.dot(x[i], y(100), 5, cls=f'p{i}')
    c.text(x[0] - 18, y(100) - 16, '100%', 20, face='-Medium', cls='p0')
    c.text(22, 226, 'LLM analyst, just before the fall', 19, 'soft', cls='say')
    c.text(22, 262, '“… strong credit quality, making a sharp', 23, face='-Italic', cls='say'); c.text(22, 292, 'decline unlikely in the near term.”', 23, face='-Italic', cls='say')
    c.text(22, 334, f'Risk of a deep cut: {answer["p1"]:.0%}', 23, face='-SemiBold', cls='say')
    c.dot(x[6], y(end), 7, 'mark', cls='end'); c.text(x[6] - 58, y(end) + 16, f'{end:.0f}%', 84, 'mark', 'Display-SemiBold', 'end', 'end', -0.03)
    return c


if __name__ == '__main__': both(draw, 'one-loan')
