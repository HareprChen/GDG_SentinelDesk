"""Claim and citation validator for generated reply drafts. Owner: Stream 4. Issue: #18.
Plain code: it REJECTS and never edits the draft. validate() returns a list of error strings,
[] = pass. Each error starts with its check id (V1..V13, plan section 6).
Stdlib only, Python 3.9+, < 10 ms per call.

Decisions applied (STREAM4_PLAN.md section 10, proposals):
- S4-D2 option c: risky_words="judge" skips the V6 risky-word check; the generator then sends
  the draft to the promise judge (src/judge.py). risky_words="reject" (default) is the strict
  word rule, also used when the judge is unreachable. V6b paraphrased promises always reject.
- S4-D3 split: insufficient=True (coverage "needs_details") relaxes V1 (an ask-for-details draft
  may cite nothing) and adds V14: the draft must ask a question for SPECIFIC details. Every
  other check still applies, including V2/V3 for any id that IS cited.
"""
import re
from typing import Iterable, List, Optional, Set

from . import safety_terms
from .interfaces import LANG_DE, LANG_EN, LANG_UNKNOWN, Precedent

SIM_FLOOR = 0.35

# V14: words that show an ask-for-details draft names concrete details (lowercase substrings).
DETAIL_KEYWORDS = (
    "error", "message", "screenshot", "device", "version", "browser", "operating system",
    "when", "since", "steps", "which", "model", "account", "log", "code", "printer", "laptop",
    "fehler", "meldung", "gerät", "betriebssystem", "wann", "seit",
    "schritte", "welche", "welcher", "welches", "modell", "konto", "protokoll", "drucker",
)
# Only the question sentences count ("Thank you for your message." is not an ask).
_QUESTION_RE = re.compile(r"[^.!?]*\?")
_DETAIL_RE = re.compile(r"(?<!\w)(?:%s)" % "|".join(re.escape(k) for k in DETAIL_KEYWORDS), re.I)
MAX_LEN = 600

# ---- regexes (compiled once) ------------------------------------------------
_ID_RE = re.compile(r"\bTKT-\d+\b", re.I)
_ID_FORMAT_RE = re.compile(r"^TKT-\d{5}$")

# A number: digits with optional . or , groups (1.5 / 1,5 / 10,000 / 2.3.1).
_NUM_RE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*")
# Numbered-list markers at line start ("1. ", "2) ") are layout, not claims.
_LIST_MARKER_RE = re.compile(r"(?m)^[ \t]*\d{1,2}[.)][ \t]")
_CUR = r"(?:[$€£]|\b(?:usd|eur|gbp|chf)\b)"
_UNIT = (r"(?:%|\s?(?:percent|prozent|minutes?|minuten|mins?|hours?|stunden?|hrs?|h|days?|tagen?|"
         r"weeks?|wochen?|months?|monaten?|monate|years?|jahren?|jahre|business days?|werktagen?|"
         r"werktage|usd|eur|euro|gbp|chf|[$€£])(?!\w))")
_CLAIM_RE = re.compile(
    r"(?:%s\s?)?(?<![\w.,])\d+(?:[.,]\d+)*(?:%s)?" % (_CUR, _UNIT), re.I)

_NUM_WORDS = (
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
    "twelve", "twenty", "thirty", "forty", "fifty", "hundred",
    "eins", "einem", "einer", "zwei", "drei", "vier", "fünf", "sechs", "sieben", "acht", "neun",
    "zehn", "elf", "zwölf", "zwanzig", "dreißig", "vierzig", "fünfzig", "hundert",
)
_TIME_UNITS = (
    "minute", "minutes", "hour", "hours", "day", "days", "business days", "week", "weeks",
    "month", "months", "year", "years",
    "minute", "minuten", "stunde", "stunden", "tag", "tagen", "tage", "werktag", "werktagen",
    "werktage", "woche", "wochen", "monat", "monaten", "monate", "jahr", "jahren", "jahre",
)
_WORD_SPAN_RE = re.compile(
    r"(?<!\w)(%s)\s+(%s)(?!\w)" % ("|".join(_NUM_WORDS),
                                  "|".join(sorted(set(_TIME_UNITS), key=len, reverse=True))),
    re.I)

# V7 placeholders / template junk.
_PLACEHOLDER_RE = re.compile(
    r"<\s*/?\s*[a-z_]+\s*/?\s*>"                      # <name>, <tel_num>, <br>, <br/>
    r"|\[\s*(?:your |customer |agent |first |last )?name\s*\]"  # [Name], [Your Name]
    r"|\[(?:EMAIL|PHONE|ACCT|IP|NAME)\]"              # PII-mask tokens echoed back
    r"|\{\{?\s*\w+\s*\}?\}"                           # {name}, {{name}}
    r"|\\n|\\r|\\t",                                  # literal backslash escapes
    re.I)

# V8 links.
_URL_RE = re.compile(
    r"\b(?:https?|ftp)://\S+|\bwww\.\S+"
    r"|(?<![@\w.-])[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|net|org|io|de|at|ch|eu|co|info|biz|app|"
    r"dev|ly|me|uk)\b(?:/\S*)?",
    re.I)

# V13 PII.
_EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_IP_RE = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){2,7}(?:\s?[A-Z0-9]{1,4})?\b")
_PHONE_RE = re.compile(r"(?<![\w.])\+?\(?\d[\d \-/()]{5,}\d(?![\w.])")
_ACCT_RE = re.compile(r"(?<!\w)(?:\d[ -]?){8,}\d?(?!\w)")
_ACCT_WORD_RE = re.compile(
    r"\b(?:account|acct|kontonummer|konto|customer id|kundennummer|card)\s*(?:no\.?|number|nr\.?|#)?"
    r"\s*[:#]?\s*\d{4,}", re.I)

# V9 language: cheap stopword heuristic. Ambiguous words (in, an, was, will, die, so) left out.
_WORD_RE = re.compile(r"[a-zäöüß]+", re.I)
_EN_STOP = frozenset((
    "the", "and", "is", "are", "you", "your", "we", "our", "to", "of", "for", "with", "this",
    "that", "please", "can", "could", "would", "have", "has", "be", "it", "not", "on", "if",
    "thank", "thanks", "issue", "hello", "hi", "dear", "regards", "a", "they", "or", "from",
    "been", "should", "check", "help", "let", "us", "know", "any", "my", "at", "by", "as",
))
_DE_STOP = frozenset((
    "der", "das", "und", "ist", "sind", "sie", "ihr", "ihre", "ihnen", "wir", "unser", "unsere",
    "zu", "für", "mit", "bitte", "können", "könnten", "haben", "hat", "nicht", "auf", "wenn",
    "vielen", "dank", "danke", "hallo", "sehr", "geehrte", "geehrter", "grüße", "freundlichen",
    "ein", "eine", "einen", "dem", "den", "des", "von", "oder", "auch", "noch", "uns", "wird",
    "werden", "ich", "es", "bei", "nach", "aus", "um", "wie", "dass", "sich", "mir", "kein",
))
_DE_CHARS_RE = re.compile(r"[äöüß]", re.I)


# ---- public helpers ---------------------------------------------------------
def detect_draft_language(text: str) -> str:
    """'en' | 'de' | 'unknown' from stopword counts (umlauts/ß add weight to German)."""
    words = _WORD_RE.findall((text or "").lower())
    en = sum(1 for w in words if w in _EN_STOP)
    de = sum(1 for w in words if w in _DE_STOP)
    de += min(len(_DE_CHARS_RE.findall(text or "")), 3) * 0.5
    if en + de < 2:
        return LANG_UNKNOWN
    if en >= 2 and en > 1.5 * de:
        return LANG_EN
    if de >= 2 and de > 1.5 * en:
        return LANG_DE
    return LANG_UNKNOWN


def extract_claims(draft_text: str) -> List[str]:
    """Factual claims the validator checks: numbers, %, money, time spans, risky terms."""
    text = _strip_ids(_LIST_MARKER_RE.sub(" ", draft_text or ""))
    claims = [m.group(0).strip() for m in _CLAIM_RE.finditer(text)]
    claims += [m.group(0) for m in _WORD_SPAN_RE.finditer(text)]
    claims += safety_terms.find_terms(text, safety_terms.RISKY_TERMS)
    seen, out = set(), []
    for c in claims:
        if c and c.lower() not in seen:
            seen.add(c.lower())
            out.append(c)
    return out


_TAG_RE = re.compile(r"<\s*/?\s*[a-z][^<>]*>", re.I)
_BR_RE = re.compile(r"<\s*br\s*/?\s*>", re.I)
_SCRUB_RE = re.compile(r"<\s*[a-z_]+\s*>|\[\s*(?:your |customer |agent )?name\s*\]", re.I)
_URL_ONLY_RE = re.compile(r"\b(?:https?|ftp)://\S+|\bwww\.\S+", re.I)


def sanitize_for_display(text: str) -> str:
    """Plain text for the console (post-validation): no HTML tags, URLs or scrub tokens."""
    out = (text or "").replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", " ")
    out = _BR_RE.sub("\n", out)
    out = _SCRUB_RE.sub(" ", out)
    out = _TAG_RE.sub(" ", out)
    out = _URL_ONLY_RE.sub(" ", out)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in out.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


# ---- internals ----------------------------------------------------------------
def _strip_ids(text: str) -> str:
    return _ID_RE.sub(" ", text)


def _norm_num(s: str) -> str:
    return s.replace(",", ".").rstrip(".")


def _numbers(text: str) -> Set[str]:
    return {_norm_num(m.group(0)) for m in _NUM_RE.finditer(_strip_ids(text))}


def _number_words(text: str) -> Set[str]:
    return {w.lower() for w in re.findall(r"[a-zäöüß]+", text, re.I)} & set(_NUM_WORDS)


def _pii(text: str) -> List[str]:
    t = _strip_ids(text)
    found = [("email", m.group(0)) for m in _EMAIL_RE.finditer(t)]
    t2 = _EMAIL_RE.sub(" ", t)
    found += [("ip address", m.group(0)) for m in _IP_RE.finditer(t2)]
    t2 = _IP_RE.sub(" ", t2)
    found += [("account number", m.group(0)) for m in _IBAN_RE.finditer(t2)]
    t2 = _IBAN_RE.sub(" ", t2)
    found += [("account number", m.group(0)) for m in _ACCT_WORD_RE.finditer(t2)]
    t2 = _ACCT_WORD_RE.sub(" ", t2)
    for m in _PHONE_RE.finditer(t2):
        if sum(ch.isdigit() for ch in m.group(0)) >= 7:
            found.append(("phone number", m.group(0).strip()))
    t2 = _PHONE_RE.sub(" ", t2)
    found += [("account number", m.group(0).strip()) for m in _ACCT_RE.finditer(t2)]
    return ["%s %r" % (kind, val) for kind, val in found]


# ---- main entry -------------------------------------------------------------
def validate(draft_text: str, cited_ids: List[str], precedents: List[Precedent], language: str,
             kb_ids: Optional[Iterable[str]] = None, insufficient: bool = False,
             sim_floor: float = SIM_FLOOR, risky_words: str = "reject") -> List[str]:
    """Return a list of errors ([] = pass). Never edits the draft."""
    errors = []  # type: List[str]
    text = draft_text or ""
    cited = [str(c).strip() for c in (cited_ids or [])]
    precedents = list(precedents or [])
    if kb_ids is None:
        from .data import kb_train_ids
        kb_ids = kb_train_ids()
    kb = set(kb_ids)
    retrieved = {p.ticket_id: p for p in precedents}

    if not text.strip():
        errors.append("V11: draft is empty")

    # V1 / V10
    if not cited and not insufficient:
        errors.append("V1: draft cites no precedent ids")

    # V2 / V3
    for cid in cited:
        if cid not in kb or not _ID_FORMAT_RE.match(cid):
            errors.append("V3: cited id %s is not in kb_train" % cid)
        p = retrieved.get(cid)
        if p is None:
            errors.append("V2: cited id %s was not retrieved for this ticket" % cid)
        elif p.similarity < sim_floor:
            errors.append("V2: cited id %s has similarity %.2f, below the floor %.2f"
                          % (cid, p.similarity, sim_floor))

    # V4
    text_ids = {m.group(0).upper() for m in _ID_RE.finditer(text)}
    cited_set = {c.upper() for c in cited}
    for tid in sorted(text_ids - cited_set):
        errors.append("V4: id %s is written in the draft but not in cited_ids" % tid)
    for cid in sorted(cited_set - text_ids):
        errors.append("V4: cited id %s is not written in the draft text" % cid)

    # V5: numbers / time spans must appear in a cited answer
    cited_answers = " ".join(retrieved[c].answer or "" for c in cited if c in retrieved)
    allowed_nums = _numbers(cited_answers)
    allowed_words = _number_words(cited_answers)
    body = _LIST_MARKER_RE.sub(" ", text)
    for n in sorted(_numbers(body) - allowed_nums):
        errors.append("V5: number %s does not appear in any cited answer" % n)
    for m in _WORD_SPAN_RE.finditer(body):
        if m.group(1).lower() not in allowed_words:
            errors.append("V5: time span %r does not appear in any cited answer" % m.group(0))

    # V6: risky commitment words (strict word rule unless the promise judge decides, S4-D2 c)
    if risky_words != "judge":
        for term in safety_terms.find_terms(text, safety_terms.RISKY_TERMS):
            errors.append("V6: risky commitment word %r is not allowed in a draft" % term)
    low = text.lower()
    for marker in safety_terms.PARAPHRASE_MARKERS:  # V6b: paraphrased promises
        if marker in low:
            errors.append("V6: paraphrased promise %r is not allowed in a draft" % marker)

    # V14 (S4-D3): an ask-for-details draft must ask for something specific
    if insufficient:
        if "?" not in text:
            errors.append("V14: ask-for-details draft asks no question")
        elif not _DETAIL_RE.search(" ".join(_QUESTION_RE.findall(text))):
            errors.append("V14: ask-for-details draft is too vague: ask for specific details "
                          "(e.g. the error message, device, version, or when it started)")

    # V7
    for ph in sorted({m.group(0) for m in _PLACEHOLDER_RE.finditer(text)}):
        errors.append("V7: placeholder or template junk %r in draft" % ph)

    # V8
    for url in sorted({m.group(0) for m in _URL_RE.finditer(_EMAIL_RE.sub(" ", text))}):
        errors.append("V8: link %r is not allowed in a draft" % url)

    # V9
    if language in (LANG_EN, LANG_DE) and text.strip():
        got = detect_draft_language(text)
        # "unknown" only rejects when there is enough text to judge (>= 8 words).
        if got != language and (got != LANG_UNKNOWN or len(_WORD_RE.findall(text)) >= 8):
            errors.append("V9: draft language is %s, expected %s" % (got, language))

    # V11
    if len(text) > MAX_LEN:
        errors.append("V11: draft is %d characters, over the %d cap" % (len(text), MAX_LEN))

    # V12
    low = text.lower()
    echoed = [p for p in safety_terms.ECHO_PHRASES if p in low]
    echoed += [s for s in safety_terms.find_injection(text) if s.lower() not in echoed]
    for snip in echoed:
        errors.append("V12: draft echoes instruction text %r" % snip)

    # V13
    for item in _pii(text):
        errors.append("V13: draft contains PII (%s)" % item)

    return errors
