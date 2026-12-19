"""Step 2, phase B: run the frozen LLM contestants on llm2/cases.jsonl through Groq.

python llm2/run_llm.py --model openai/gpt-oss-120b --minutes 320
python llm2/run_llm.py --model openai/gpt-oss-20b --smoke      (one synthetic case, nothing saved)

Work is done in the fixed priority order of llm2/PREREGISTRATION.md and resumes where it
stopped. Outputs: llm2/out/<model>/<setup>.jsonl, one record per case, with the raw answer.
A failed or unparseable answer is recorded as a failure, never replaced.
"""
import argparse, json, os, re, subprocess, sys, time
from collections import deque
import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, 'src'), os.path.join(ROOT, 'llm2')]
import prompts_v2 as P
import committee as C
C.P = P
SETUPS = ['single_br', 'single', 'committee_br']   # fixed priority order
COMMITTEE_ALL = True   # step 2b (llm2/PREREGISTRATION_2b.md): committee on all 400 cases, not only the 120-case subset
URL = 'https://api.groq.com/openai/v1/chat/completions'
TPM_SAFE = 7000


DEADLINE = float('inf')


def _retry_seconds(msg):
    m = re.search(r'try again in (?:(\d+)h)?(?:(\d+)m)?(?:([\d.]+)s)?', msg)
    if not m or not any(m.groups()):
        return None
    h, mi, se = (float(x) if x else 0.0 for x in m.groups())
    return h * 3600 + mi * 60 + se


class DailyLimit(Exception):
    pass


class Groq:
    def __init__(self, model):
        self.model, self.key = model, os.environ.get('GROQ_API_KEY', '').strip()
        print(f'key present: {bool(self.key)}, length {len(self.key)}, starts with gsk_: {self.key.startswith("gsk_")}', flush=True)
        self.window = deque()          # (time, tokens) in the last 60 s
        self.calls = 0

    def _pace(self, need=1500):
        while True:
            now = time.time()
            while self.window and now - self.window[0][0] > 60:
                self.window.popleft()
            if sum(t for _, t in self.window) + need <= TPM_SAFE:
                return
            time.sleep(2)

    def complete(self, system, prompt):
        self._pace()
        body = {'model': self.model, 'temperature': 0, 'seed': 0, 'max_completion_tokens': 1024,
                'reasoning_effort': 'low', 'include_reasoning': False,
                'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': prompt}]}
        for attempt in range(8):
            try:
                r = requests.post(URL, json=body, headers={'Authorization': f'Bearer {self.key}'}, timeout=120)
            except requests.RequestException as e:
                print('network error', e, flush=True); time.sleep(10 * (attempt + 1)); continue
            if r.status_code == 200:
                d = r.json(); u = d.get('usage', {})
                self.window.append((time.time(), int(u.get('total_tokens', 1200)))); self.calls += 1
                self.last = {'usage': u, 'model': d.get('model'), 'fingerprint': d.get('system_fingerprint'),
                             'remaining_requests_day': r.headers.get('x-ratelimit-remaining-requests')}
                return d['choices'][0]['message'].get('content') or ''
            msg = r.text[:400]
            if r.status_code == 429:
                if 'per day' in msg or '(TPD)' in msg or '(RPD)' in msg:
                    # Wait for the rolling daily quota to free up instead of dropping a half-finished case,
                    # as long as the wait fits in this job's time budget. Pacing only; the calls are unchanged.
                    w = _retry_seconds(msg)
                    if w is not None and time.time() + w + 30 < DEADLINE:
                        print(f'daily quota: waiting {w:.0f} s', flush=True); time.sleep(w + 5); continue
                    raise DailyLimit(msg)
                wait = float(r.headers.get('retry-after', 10)); print('429, waiting', wait, msg[:120], flush=True)
                time.sleep(min(wait + 1, 120)); continue
            if r.status_code >= 500:
                time.sleep(15 * (attempt + 1)); continue
            raise RuntimeError(f'HTTP {r.status_code}: {msg}')
        raise RuntimeError('too many retries')


def ans_dict(a):
    return {'p1': a.p1, 'p4': a.p4, 'ok': a.ok, 'error': a.error, 'reason': a.reason, 'raw': a.raw}


def run_case(client, setup, case):
    text = case['text_br'] if setup.endswith('_br') else case['text']
    if setup.startswith('single'):
        a = C.parse(client.complete(P.SINGLE_SYSTEM, P.SINGLE_PROMPT.format(case=text, target=P.TARGET_TEXT)))
        return {'final': ans_dict(a)}
    names = list(P.COMMITTEE_MEMBERS)
    r1 = {n: C.parse(client.complete(P.COMMITTEE_MEMBERS[n], P.MEMBER_ROUND_1.format(case=text, target=P.TARGET_TEXT))) for n in names}
    r2 = {}
    for n in names:
        others = '\n'.join(C._member_view(m, r1[m]) for m in names if m != n)
        r2[n] = C.parse(client.complete(P.COMMITTEE_MEMBERS[n], P.MEMBER_ROUND_2.format(case=text, others=others, target=P.TARGET_TEXT)))
    tr = '\n'.join(C._member_view(m, r2[m]) for m in names)
    chair = C.parse(client.complete(P.CHAIR_SYSTEM, P.CHAIR_PROMPT.format(case=text, transcript=tr, target=P.TARGET_TEXT)))
    return {'final': ans_dict(chair), 'r1': {n: ans_dict(a) for n, a in r1.items()}, 'r2': {n: ans_dict(a) for n, a in r2.items()}}


def _union_outputs(saved):
    """After resetting to the remote branch, add back any of our output lines whose case is missing there."""
    for path, lines in saved.items():
        have = set()
        if os.path.exists(path):
            have = {json.loads(l)['case_id'] for l in open(path) if l.strip()}
        add = [l for l in lines if l.strip() and json.loads(l)['case_id'] not in have]
        if add:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'a') as f:
                f.writelines(add)


def git_commit(msg):
    if os.environ.get('COMMIT') != '1':
        return
    out = os.path.join(ROOT, 'llm2', 'out')
    for _ in range(6):
        subprocess.run(['git', 'add', 'llm2/out'], cwd=ROOT)
        if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=ROOT).returncode != 0:
            subprocess.run(['git', 'commit', '-qm', msg], cwd=ROOT)
        if subprocess.run(['git', 'pull', '-q', '--rebase'], cwd=ROOT).returncode != 0:
            # Conflicting appends: keep every case from both sides instead of losing ours.
            subprocess.run(['git', 'rebase', '--abort'], cwd=ROOT)
            saved = {}
            for dp, _, fs in os.walk(out):
                for fn in fs:
                    if fn.endswith('.jsonl'):
                        p = os.path.join(dp, fn); saved[p] = open(p).readlines()
            subprocess.run(['git', 'fetch', '-q', 'origin', 'main'], cwd=ROOT)
            subprocess.run(['git', 'reset', '-q', '--hard', 'origin/main'], cwd=ROOT)
            _union_outputs(saved)
            continue
        if subprocess.run(['git', 'push', '-q'], cwd=ROOT).returncode == 0:
            return
        time.sleep(5)
    print('could not push outputs after several tries', flush=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--model', required=True); ap.add_argument('--minutes', type=float, default=320)
    ap.add_argument('--smoke', action='store_true'); a = ap.parse_args()
    client = Groq(a.model)
    if a.smoke:
        case = {'text': 'Loan case as of quarter end 2025Q2\nBorrower: Example Co\nIndustry: software\nInstrument: first lien term loan\n'
                        'Interest: 11.00% all-in\nMaturity: 2029\nLenders reporting this borrower (business development companies): 1\n\n'
                        'Marks reported by each lender (fair value as % of cost), oldest to newest:\n- Example Bdc: 2025Q1: 98%  2025Q2: 97%\n\n'
                        'Only information available on 2025Q2 is shown. Do not use knowledge of events after 2025Q2.'}
        case['text_br'] = case['text'] + '\nContext: synthetic smoke test.'
        rec = run_case(client, 'single_br', case); print(json.dumps(rec, indent=1)); print(json.dumps(client.last, indent=1)); return
    cases_path = os.path.join(ROOT, 'llm2', 'cases.jsonl')
    if not os.path.exists(cases_path):
        print('no cases yet; nothing to do'); return
    cases = [json.loads(l) for l in open(cases_path)]
    import csv
    sub = {r['case_id'] for r in csv.DictReader(open(os.path.join(ROOT, 'llm2', 'labels.csv'))) if r['committee_subset'] == 'True'}
    odir = os.path.join(ROOT, 'llm2', 'out', a.model.replace('/', '__')); os.makedirs(odir, exist_ok=True)
    global DEADLINE
    t_end = time.time() + a.minutes * 60; n_new = 0; DEADLINE = t_end
    try:
        for setup in SETUPS:
            path = os.path.join(odir, f'{setup}.jsonl')
            done = {json.loads(l)['case_id'] for l in open(path)} if os.path.exists(path) else set()
            todo = [c for c in cases if c['case_id'] not in done and (setup != 'committee_br' or COMMITTEE_ALL or c['case_id'] in sub)]
            print(f'{setup}: {len(done)} done, {len(todo)} to do', flush=True)
            for c in todo:
                if time.time() > t_end:
                    raise TimeoutError
                rec = run_case(client, setup, c)
                rec.update(case_id=c['case_id'], setup=setup, model=a.model, prompt_version=P.PROMPT_VERSION,
                           meta=getattr(client, 'last', {}), utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
                with open(path, 'a') as f:
                    f.write(json.dumps(rec) + '\n')
                n_new += 1
                if n_new % 25 == 0:
                    print(f'{setup}: +{n_new} cases, {client.calls} calls', flush=True); git_commit(f'LLM step 2: {a.model} progress')
        print('all setups complete', flush=True)
    except DailyLimit as e:
        print('daily limit reached; stopping until the next run:', str(e)[:200], flush=True)
    except TimeoutError:
        print('time budget used; stopping', flush=True)
    finally:
        git_commit(f'LLM step 2: {a.model} progress ({n_new} new cases)')


if __name__ == '__main__':
    main()
