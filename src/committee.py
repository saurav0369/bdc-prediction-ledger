"""
LLM contestants (milestones 3 and 4): a single analyst call, and a roleplay credit
committee. Provider-agnostic: pass any client with .complete(system, prompt) -> str.

A failed or unparseable answer is recorded as a failure, never silently replaced
with 0.5, so failure rates are reported alongside scores.
"""
import hashlib
import json
import re
from dataclasses import dataclass, field

import prompts as P


def prompts_hash():
    """SHA-256 of the frozen prompt file, recorded with every prediction."""
    import inspect
    return hashlib.sha256(inspect.getsource(P).encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- case text

def format_case(case):
    """case: dict with asof, borrower, industry, instrument, rate, spread, maturity,
    marks = {lender_name: [(quarter, fv_to_cost), ...]}"""
    rate = case.get("rate")
    spread = case.get("spread")
    rate_text = ", ".join(x for x in [
        f"{rate:.2%} all-in" if rate is not None else "",
        f"benchmark + {spread:.2%}" if spread is not None else "",
    ] if x) or "not reported"
    lines = []
    for lender, series in sorted(case["marks"].items()):
        cells = "  ".join(f"{q}: {v:.0%}" for q, v in series)
        lines.append(f"- {lender}: {cells}")
    return P.CASE_TEMPLATE.format(
        asof=case["asof"], borrower=case["borrower"], industry=case.get("industry") or "not reported",
        instrument=case.get("instrument") or "not reported", rate_text=rate_text,
        maturity=case.get("maturity") or "not reported", n_lenders=len(case["marks"]),
        marks_table="\n".join(lines),
    )


# ---------------------------------------------------------------- parsing

@dataclass
class Answer:
    p1: float = None
    p4: float = None
    reason: str = ""
    ok: bool = False
    error: str = ""
    raw: str = ""


def parse(text):
    a = Answer(raw=text)
    m = re.search(r"\{.*\}", text or "", flags=re.S)
    if not m:
        a.error = "no JSON object"
        return a
    try:
        d = json.loads(m.group(0))
        p1, p4 = float(d["p_next_quarter"]), float(d["p_next_four_quarters"])
    except Exception as e:  # noqa: BLE001
        a.error = f"bad JSON: {e}"
        return a
    if not (0 <= p1 <= 1 and 0 <= p4 <= 1):
        a.error = f"probability out of range: {p1}, {p4}"
        return a
    if p4 < p1:
        a.error = f"incoherent: four-quarter {p4} below one-quarter {p1}"
        a.p1, a.p4 = p1, p4  # kept for the incoherence count, flagged not ok
        return a
    a.p1, a.p4, a.reason, a.ok = p1, p4, str(d.get("reason", ""))[:500], True
    return a


# ---------------------------------------------------------------- contestants

def run_single(client, case):
    text = format_case(case)
    return parse(client.complete(P.SINGLE_SYSTEM, P.SINGLE_PROMPT.format(case=text, target=P.TARGET_TEXT)))


@dataclass
class CommitteeResult:
    final: Answer
    members_r1: dict = field(default_factory=dict)
    members_r2: dict = field(default_factory=dict)
    transcript: str = ""


def _member_view(name, ans):
    p1 = f"{ans.p1:.0%}" if ans.p1 is not None else "n/a"
    p4 = f"{ans.p4:.0%}" if ans.p4 is not None else "n/a"
    return f"- {name}: {ans.reason or ans.error} (next quarter {p1}, four quarters {p4})"


def run_committee(client, case):
    text = format_case(case)
    r1 = {}
    for name, system in P.COMMITTEE_MEMBERS.items():
        r1[name] = parse(client.complete(system, P.MEMBER_ROUND_1.format(case=text, target=P.TARGET_TEXT)))
    r2 = {}
    for name, system in P.COMMITTEE_MEMBERS.items():
        others = "\n".join(_member_view(n, a) for n, a in r1.items() if n != name)
        r2[name] = parse(client.complete(system, P.MEMBER_ROUND_2.format(
            case=text, others=others, target=P.TARGET_TEXT)))
    transcript = "\n".join(_member_view(n, a) for n, a in r2.items())
    final = parse(client.complete(P.CHAIR_SYSTEM, P.CHAIR_PROMPT.format(
        case=text, transcript=transcript, target=P.TARGET_TEXT)))
    return CommitteeResult(final=final, members_r1=r1, members_r2=r2, transcript=transcript)


# ---------------------------------------------------------------- clients

class AnthropicClient:
    def __init__(self, model, temperature=0.0, max_tokens=400):
        import anthropic
        self.c, self.model, self.t, self.mt = anthropic.Anthropic(), model, temperature, max_tokens

    def complete(self, system, prompt):
        r = self.c.messages.create(model=self.model, system=system, temperature=self.t,
                                   max_tokens=self.mt, messages=[{"role": "user", "content": prompt}])
        return "".join(b.text for b in r.content if getattr(b, "type", "") == "text")


class OpenAICompatibleClient:
    """Works with OpenAI and any OpenAI-compatible endpoint (e.g. local or open models)."""
    def __init__(self, model, base_url=None, temperature=0.0, max_tokens=400):
        from openai import OpenAI
        self.c = OpenAI(base_url=base_url) if base_url else OpenAI()
        self.model, self.t, self.mt = model, temperature, max_tokens

    def complete(self, system, prompt):
        r = self.c.chat.completions.create(
            model=self.model, temperature=self.t, max_tokens=self.mt,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}])
        return r.choices[0].message.content or ""
