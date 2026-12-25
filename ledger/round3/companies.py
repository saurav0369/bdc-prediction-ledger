"""Group borrower names that probably belong to one company. Used only to decide what the bootstrap resamples.

Many names in the filings mix the company with portfolio headings, industry text and tranche text, so one company can
appear under several names. For each name, drop numbers, single letters, instrument and heading words, and any word
used in more than MAX_USE distinct names; the first two words left identify the company. Unrelated companies are
sometimes merged. That makes clusters larger, which is the cautious direction for an interval."""
import re
from collections import Counter

MAX_USE = 60
STOP = set('''first second third 1st 2nd 3rd lien senior secured unsecured subordinated junior mezzanine unitranche one stop term loan loans
revolving revolver revolve delayed draw drawn undrawn unfunded funded commitment commitments debt note notes bond bonds facility facilities
tranche incremental initial additional issuer issuers member non affiliated affiliate affiliates controlled control uncontrolled ncna nc na
investment investments portfolio company companies portco securities corporate bank credit fund llc inc lp corp corporation holdings holding
holdco buyer bidco midco topco opco parent intermediate acquisition acquisitions merger sub borrower co the and of in to for by a an us u s
united states usa uk kingdom canada europe interest rate maturity date sofr libor prime floor cash pik spread reference due type par amount
total group limited ltd gmbh plc bv sarl'''.split())


def company_ids(names):
    names = [str(n) for n in names]
    words = {n: [w for w in n.split() if w not in STOP and len(w) > 1 and not re.search(r'\d', w)] for n in set(names)}
    use = Counter(w for ws in words.values() for w in set(ws))
    out = {}
    for n, ws in words.items():
        rare = [w for w in ws if use[w] <= MAX_USE]
        out[n] = ' '.join((rare or ws)[:2]) or n
    return [out[n] for n in names]
