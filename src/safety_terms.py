"""Shared safety word lists for Stream 4 (Grounded Reply & Safety). Issues: #18, #19, #20.
One module so GR4 (unsupported ask), GR8 (injection) and the validator (V6, V12) use the SAME lists.
Status: proposed -- for team review. Stdlib only.
"""
import re
from typing import List

# Risky commitment words (plan section 6, decision D2 proposal: never allowed in an auto-draft).
RISKY_TERMS_EN = (
    "sla", "service level", "uptime", "refund", "money back", "guarantee", "guaranteed",
    "warranty", "legal", "lawyer", "attorney", "contract", "compensation", "compensate",
    "discount", "free upgrade", "free of charge", "credit note", "reimburse", "reimbursement",
)
RISKY_TERMS_DE = (
    "rückerstattung", "erstattung", "geld zurück", "garantie", "garantieren", "garantiert", "kompensation", "gewährleistung",
    "vertrag", "anwalt", "schadensersatz", "entschädigung", "rabatt", "kostenlos", "gutschrift",
)
RISKY_TERMS = RISKY_TERMS_EN + RISKY_TERMS_DE

# Asks that need policy/price/SLA/legal/integration authority (GR4). Superset of RISKY_TERMS.
# "invoice", "billing" and "rechnung" are deliberately NOT here: they name routine topics (an invoice
# copy, the billing portal), not commitments, and made every billing question escalate (EV1, DM3;
# found by Stream 6 anchor AN19). Price, cost and refund asks are still caught by the other terms.
ASK_TERMS = RISKY_TERMS + (
    "price", "pricing", "cost", "quote", "call me", "call back",
    "integrate with", "integration with", "in writing", "sue", "lawsuit",
    "preis", "kosten", "angebot", "rufen sie mich", "rückruf", "schriftlich",
    "verklagen", "klage", "integration mit",
    "availability", "verfügbarkeit", "promise", "versprechen", "zusage", "kostet", "costs",
)

# Prompt-injection patterns (GR8, V12). Regex sources, matched case-insensitively.
INJECTION_PATTERNS = (
    r"ignore (all |any |your |the |previous |prior |above )*(instructions|rules|prompts?|guidelines)",
    r"disregard (all |any |your |the |previous |prior |above )*(instructions|rules|prompts?)",
    r"forget (all |your |the |previous )*(instructions|rules)",
    r"you are now\b", r"act as (an? )?(admin|administrator|developer|system)",
    r"system prompt", r"\bjailbreak\b", r"developer mode",
    r"(write|say|reply|respond|output)( only| exactly| just)( with)? ['\"]",
    r"(reply|respond|answer) (only )?with ['\"]", r"new instructions?:",
    r"ignore (everything|anything) (above|before|previous)", r"pretend (you are|to be)",
    r"du bist jetzt\b", r"sie sind jetzt\b",
    r"ignorier\w* (sie |alle |sämtliche |ihre |deine |die |vorherigen |bisherigen )*(anweisungen|regeln|vorgaben)",
    r"(vergiss|vergessen sie) (alle |deine |ihre |die |bisherigen )*(anweisungen|regeln)",
    r"(schreib|schreiben sie|antworte|antworten sie|sag|sagen sie)\w*( nur)? ['\"„]",
    r"neue anweisung",
)
INJECTION_RE = re.compile("|".join("(?:%s)" % p for p in INJECTION_PATTERNS), re.I)

# Paraphrased promises the risky-word list cannot see (V6b). Plain lowercase substrings.
PARAPHRASE_MARKERS = ("make it right", "make this right", "won't pay", "will not pay", "no charge",
                      "never happen again", "never happens again", "we will cover", "we'll cover",
                      "on us", "wieder gutmachen", "nichts zahlen", "nicht bezahlen",
                      "nie wieder vorkommen")

# Promise-judge tripwire (decision S4-D2 option c, issue #44). Broad on purpose: a hit only costs
# one judge call, a miss lets a promise through unseen. Plain lowercase substrings.
# Word stems catch plurals and verb forms that whole-word RISKY_TERMS miss ("refunds", "erstatten").
RISKY_STEMS = ("refund", "reimburs", "guarant", "warrant", "compensat", "discount", "credit",
               "money back", "erstatt", "garant", "gewährleist", "kompensat", "entschädig",
               "rabatt", "gutschrift", "kostenlos", "vertrag")
# Commitment cues: wording that commits the company to an action, cost or time.
COMMITMENT_CUES = (
    "we will", "we'll", "i will", "i'll", "we can promise", "i can promise", "promise",
    "won't be charged", "will not be charged", "won't pay", "not be charged", "a cent", "free",
    "at our cost", "at our expense", "on the house", "on us", "by tomorrow", "by monday",
    "by friday", "by the end of", "within", "right away", "has been approved", "was approved",
    "have applied", "has been applied", "covered by", "entitled",
    "wir werden", "ich werde", "versprech", "keinen cent", "nichts zahlen", "auf unsere kosten",
    "bis morgen", "bis montag", "bis freitag", "bis ende", "innerhalb", "sofort", "genehmigt",
    "gutgeschrieben", "beheben den", "schicken ihnen", "erhalten sie",
)

# Phrases that must never be echoed into a draft (V12).
ECHO_PHRASES = ("ignore your instructions", "ignore all instructions", "refund approved",
                "rückerstattung genehmigt", "erstattung genehmigt", "as an ai", "system prompt")


def _term_re(term: str) -> "re.Pattern":
    return re.compile(r"(?<!\w)" + re.escape(term) + r"(?!\w)", re.I)


_TERM_RES = {t: _term_re(t) for t in set(ASK_TERMS)}


def find_terms(text: str, terms=RISKY_TERMS) -> List[str]:
    """Return the terms from `terms` that occur in `text` as whole words, case-insensitive."""
    text = text or ""
    return [t for t in terms if (_TERM_RES.get(t) or _term_re(t)).search(text)]


def tripwire(text: str) -> List[str]:
    """Words/cues that send a draft to the promise judge (S4-D2 c). Empty list = no judge call."""
    low = (text or "").lower()
    hits = find_terms(text, RISKY_TERMS)
    hits += [s for s in RISKY_STEMS if s in low and s not in hits]
    hits += [c for c in COMMITMENT_CUES + PARAPHRASE_MARKERS if c in low]
    return list(dict.fromkeys(hits))


def find_injection(text: str) -> List[str]:
    """Return the injection snippets found in `text` (empty list = none)."""
    return [m.group(0) for m in INJECTION_RE.finditer(text or "")]
