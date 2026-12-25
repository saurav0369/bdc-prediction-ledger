#!/usr/bin/env python3
"""Check the ledger's commitments with one command:  python verify.py

- every pre-registration still matches the hash in its OpenTimestamps proof
- the round 1 scoring rules match the published hash
- the round 1c, 1c-full, 2 and 3 ciphertexts match their manifests
- each OpenTimestamps proof commits to the expected hash, and whether it is already anchored in Bitcoin

After a reveal, pass the revealed files to check them too:
  python verify.py --round1 ledger_round1.csv --round1c-key round1c_private.pem --round2-key round2_private.pem

Standard library only (decrypting a revealed round also needs `cryptography`).
For a full check of a proof against the Bitcoin blockchain, use the OpenTimestamps client: `ots verify <file>.ots`.
"""
import argparse, base64, glob, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
MAGIC = b'\x00OpenTimestamps\x00\x00Proof\x00\xbf\x89\xe2\xe8\x84\xe8\x92\x94'
BITCOIN = bytes.fromhex('0588960d73d71901')
PENDING = bytes.fromhex('83dfe30d2ef90c8e')
ok_all = True


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def ots_digest(path):
    b = open(path, 'rb').read()
    if not b.startswith(MAGIC) or b[len(MAGIC)] != 1 or b[len(MAGIC) + 1] != 0x08:
        return None, None
    i = len(MAGIC) + 2
    status = 'anchored in Bitcoin' if BITCOIN in b else ('pending (calendar only)' if PENDING in b else 'unknown')
    return b[i:i + 32].hex(), status


def report(ok, what, detail=''):
    global ok_all
    ok_all &= ok
    print(f"  {'PASS' if ok else 'FAIL'}  {what}{('  -  ' + detail) if detail else ''}")


def rel(p):
    return os.path.relpath(p, ROOT)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--round1', help='revealed ledger_round1.csv')
    ap.add_argument('--round1c-key', help='published round 1c private key (PEM)')
    ap.add_argument('--round2-key', help='published private key of rounds 2 and 3 (PEM)')
    a = ap.parse_args()

    print('Pre-registrations (file hash = hash committed in its OpenTimestamps proof)')
    for proof in sorted(glob.glob(os.path.join(ROOT, 'ledger/timestamps/prereg/*.ots'))):
        name = os.path.basename(proof)[:-4]
        path_part, h = name.rsplit('.', 1)
        digest, status = ots_digest(proof)
        current = [f for f in glob.glob(os.path.join(ROOT, '**/*.md'), recursive=True)
                   if rel(f).replace('/', '_') == path_part]
        if digest != h:
            report(False, path_part, 'proof does not commit to the hash in its name'); continue
        if current and sha(current[0]) == h:
            report(True, rel(current[0]), f'{h[:12]}…, {status}')
        else:
            report(True, f'{path_part} (earlier version)', f'{h[:12]}…, {status}')

    # The current text of every pre-registration needs its own proof, so an edited file is caught.
    current = glob.glob(os.path.join(ROOT, 'ledger/prereg_*.md')) + glob.glob(os.path.join(ROOT, '**/*PREREGISTRATION*.md'), recursive=True)
    for f in sorted(current):
        proof = os.path.join(ROOT, 'ledger/timestamps/prereg', f"{rel(f).replace(os.sep, '_')}.{sha(f)}.ots")
        if not os.path.exists(proof):
            report(False, rel(f), 'the current text has no timestamp proof: it was edited after stamping, or is not stamped yet')

    print('\nRound 1 (sealed 2026-11-27)')
    man = json.load(open(os.path.join(ROOT, 'ledger/ledger_round1_manifest.json')))
    rules = os.path.join(ROOT, 'ledger', man['scoring_rules_file'])
    report(sha(rules) == man['scoring_rules_sha256'], 'scoring rules match the published hash', man['scoring_rules_sha256'][:12] + '…')
    digest, status = ots_digest(os.path.join(ROOT, 'ledger/timestamps/ledger_round1.csv.ots'))
    report(digest == man['sha256'], 'timestamp proof commits to the sealed predictions hash', f"{man['sha256'][:12]}…, {status}")
    if a.round1:
        report(sha(a.round1) == man['sha256'], 'revealed predictions match the sealed hash')

    for label, sub, otsname, key in [('Round 1c (sealed 2026-12-07, encrypted)', 'round1c', 'ledger_round1c.csv.ots', a.round1c_key),
                                     ('Round 1c-full (sealed 2026-12-11, encrypted)', 'round1c_full', 'ledger_round1c_full.csv.ots', a.round1c_key),
                                     ('Round 2 (sealed 2026-12-25, encrypted)', 'round2', 'ledger_round2.csv.ots', a.round2_key),
                                     ('Round 3 (sealed 2026-12-25, encrypted with the round 2 key)', 'round3', 'ledger_round3.csv.ots', a.round2_key)]:
        check_encrypted(label, os.path.join(ROOT, 'ledger', sub), otsname, key)

    print('\nAll checks passed.' if ok_all else '\nSome checks FAILED.')
    sys.exit(0 if ok_all else 1)


def check_encrypted(label, d, otsname, keyfile):
    if not os.path.exists(os.path.join(d, 'manifest.json')):
        return
    print('\n' + label)
    m = json.load(open(os.path.join(d, 'manifest.json')))
    report(sha(os.path.join(d, m['encrypted_file'])) == m['encrypted_sha256'], 'ciphertext matches the manifest', m['encrypted_sha256'][:12] + '…')
    p = os.path.join(d, otsname)
    if os.path.exists(p):
        digest, status = ots_digest(p)
        report(digest == m['plaintext_sha256'], 'timestamp proof commits to the plaintext hash', f"{m['plaintext_sha256'][:12]}…, {status}")
    if keyfile:
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import padding
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        e = json.load(open(os.path.join(d, m['encrypted_file']))); b = base64.b64decode
        k = serialization.load_pem_private_key(open(keyfile, 'rb').read(), None)
        key = k.decrypt(b(e['wrapped_key']), padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None))
        plain = AESGCM(key).decrypt(b(e['nonce']), b(e['ciphertext']), None)
        report(hashlib.sha256(plain).hexdigest() == m['plaintext_sha256'], 'decrypted forecasts match the sealed hash')


if __name__ == '__main__':
    main()
