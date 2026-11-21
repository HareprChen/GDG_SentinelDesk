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


def find_injection(text: str) -> List[str]:
    """Return the injection snippets found in `text` (empty list = none)."""
    return [m.group(0) for m in INJECTION_RE.finditer(text or "")]
