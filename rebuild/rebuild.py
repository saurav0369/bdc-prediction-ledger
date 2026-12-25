"""Rebuild the round 1c forecasts from the frozen code and compare them with the published plaintext hashes.
Output is encrypted with the round 2 public key; no plaintext leaves the runner."""
import glob, hashlib, json, os, shutil, subprocess, sys
sys.path.insert(0, 'ledger/round1c')
W = '/tmp/w'; D = f'{W}/bdc_data'
want = {'full': json.load(open('ledger/round1c_full/manifest.json'))['plaintext_sha256'],
        'first': json.load(open('ledger/round1c/manifest.json'))['plaintext_sha256']}
log = []


def say(*a):
    print(*a, flush=True); log.append(' '.join(map(str, a)))


def run(tag):
    env = dict(os.environ, WORKDIR=W, NBOOT='5')
    r = subprocess.run([sys.executable, 'ledger/round1c/forecast.py'], env=env, capture_output=True, text=True)
    say(tag, 'exit', r.returncode, r.stdout[-400:].replace('\n', ' | '), r.stderr[-300:] if r.returncode else '')
    if r.returncode:
        return False
    b = open(f'{W}/ledger_round1c.csv', 'rb').read(); h = hashlib.sha256(b).hexdigest()
    hit = [k for k, v in want.items() if v == h]
    say(tag, 'sha', h, 'rows', b.count(b'\n') - 1, 'MATCHES ' + hit[0] if hit else 'no match')
    if hit:
        from forecast import encrypt
        json.dump(encrypt(b, 'ledger/round2/public_key.pem'), open(f'rebuild/{hit[0]}.enc.json', 'w'))
    return bool(hit)


ua = 'Saurav Sharma sauravsharma0369@gmail.com'
subprocess.run([sys.executable, 'src/bdc_audit.py', '--out', D, '--user-agent', ua], check=True, stdout=subprocess.DEVNULL)
zips = sorted(glob.glob(f'{D}/zips/*'))
say('zips', len(zips), [os.path.basename(z) for z in zips[-5:]])
run('all files')
for k in (1, 2):   # earlier states of the data: leave out the newest monthly files
    gone = sorted(glob.glob(f'{D}/zips/*'))[-1]
    say('leaving out', os.path.basename(gone)); os.remove(gone)
    for f in glob.glob(f'{D}/*.parquet'):
        os.remove(f)
    r = subprocess.run([sys.executable, 'src/bdc_audit.py', '--out', D, '--offline'], capture_output=True, text=True)
    if r.returncode:
        say('offline rebuild failed', r.stderr[-300:]); break
    run(f'minus {k}')
open('rebuild/log.txt', 'w').write('\n'.join(log) + '\n')
