"""PII mask applied to ticket and precedent text before any LLM API call (BONUS).
Owner: Stream 4 (Grounded Reply & Safety). Issue: #22 (S4-9, SC7, NFR-6). Stdlib only.

Order matters: EMAIL -> IP -> PHONE -> ACCT (IP before the number patterns).
Covers: email addresses; IPv4 addresses; phone numbers in international (+49 / 0049), German
national (0170 1234567, 030/1234567, 089-12345678) and US ((555) 123-4567, 555-123-4567) formats;
IBANs, card numbers (13-19 digits in groups), keyword-led account/customer numbers (5+ digits) and
any bare run of 8+ digits. Does NOT catch names, postal addresses, IPv6, or numbers written in words.
Left alone on purpose: ticket ids (TKT-03412), dates, times, version numbers (2.4.1), short numbers.
"""
import os
import re
from typing import Optional, Tuple

TOKEN_EMAIL, TOKEN_IP, TOKEN_PHONE, TOKEN_ACCT = "[EMAIL]", "[IP]", "[PHONE]", "[ACCT]"


class PIIError(ValueError):
    """Raised when text that must be masked still contains raw PII."""


def enabled() -> bool:
    """Read env SENTINEL_PII_MASK each call (default on). "0", "false", "off", "no" disable it."""
    return os.environ.get("SENTINEL_PII_MASK", "1").strip().lower() not in ("0", "false", "off", "no", "")


PII_MASK_ENABLED = enabled()

_EMAIL_RE = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
_OCTET = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
_IP_RE = re.compile(r"(?<![\w.])%s(?:\.%s){3}(?![\w]|\.\d)" % (_OCTET, _OCTET))

_SEP = r"[ \-/]"
_PHONE_RES = (
    # international: +49 170 1234567, 0049-30-1234567, +49 (0)30 1234567, +1 (555) 123-4567
    re.compile(r"(?<![\w+./-])(?:\+|00)\d{1,3}(?:%s?\(0\))?(?:%s?\(?\d+\)?){1,6}(?![\w])" % (_SEP, _SEP)),
    # parenthesised area code: (555) 123-4567, (030) 1234567
    re.compile(r"(?<![\w)])\(\d{2,5}\)%s?\d{2,}(?:%s\d{2,}){0,3}(?![\w-])" % (_SEP, _SEP)),
    # German national with leading 0 and a separator: 0170 1234567, 030/1234567, 089-123 456 78
    re.compile(r"(?<![\w./-])0\d{2,4}%s\d{3,}(?:%s\d{2,}){0,3}(?![\w./-])" % (_SEP, _SEP)),
    # US style groups: 555-123-4567, 555.123.4567, 555 123 4567
    re.compile(r"(?<![\w./-])\d{3}([ .\-])\d{3}\1\d{4}(?![\w./-])"),
)

_ACCT_RES = (
    # IBAN, compact or in groups of 4: DE89370400440532013000, DE89 3704 0044 0532 0130 00
    re.compile(r"(?<![\w])[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,3})?(?![\w])"),
    # card numbers: 4111 1111 1111 1111, 4111-1111-1111-1111
    re.compile(r"(?<![\w-])\d{4}(?:[ \-]\d{4}){2,3}(?:[ \-]\d{1,3})?(?![\w-])"),
    # keyword-led account/customer numbers (the number only is replaced)
    re.compile(r"(?i)((?:account|acct|customer|client|kunden|konto|vertrags|member)\s*"
               r"(?:no\.?|nr\.?|number|nummer|id|#)?\s*[:#]?\s*)(\d[\d \-]{3,}\d)(?![\w-])"),
    re.compile(r"(?i)((?:kundennummer|kontonummer|vertragsnummer|account\s*number|customer\s*number)"
               r"\s*[:#]?\s*)(\d[\d \-]{3,}\d)(?![\w-])"),
    # any bare run of 8+ digits
    re.compile(r"(?<![\w.\-])\d{8,}(?![\w.\-])"),
)

_DATE_RE = re.compile(r"^\d{4}[-/]\d{1,2}[-/]\d{1,2}$|^\d{1,2}[-/]\d{1,2}[-/]\d{2,4}$")


def _digits(s: str) -> int:
    return sum(c.isdigit() for c in s)


_IBAN_HEAD_RE = re.compile(r"(?<![\w])[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4})* ?$")


def _phone_sub(m: "re.Match") -> str:
    s = m.group(0)
    if _DATE_RE.match(s.strip()) or not 7 <= _digits(s) <= 15:
        return s
    if _IBAN_HEAD_RE.search(m.string[max(0, m.start() - 40):m.start()]):
        return s  # tail of a spaced IBAN: leave it for the ACCT step
    return TOKEN_PHONE


def _acct_sub(m: "re.Match") -> str:
    if m.re.groups >= 2 and m.lastindex and m.lastindex >= 2:
        return m.group(1) + TOKEN_ACCT
    return TOKEN_ACCT


def _count_sub(regex: "re.Pattern", repl, text: str, token: str) -> Tuple[str, int]:
    out = regex.sub(repl, text)
    before = text.count(token)
    return out, out.count(token) - before


def mask(text: Optional[str]) -> Tuple[str, int]:
    """Replace PII with [EMAIL] [IP] [PHONE] [ACCT], in that order. Returns (masked_text, n_masked).
    None -> ("", 0). Never raises."""
    if not text:
        return "", 0
    out, total = text, 0
    out, n = _count_sub(_EMAIL_RE, TOKEN_EMAIL, out, TOKEN_EMAIL)
    total += n
    out, n = _count_sub(_IP_RE, TOKEN_IP, out, TOKEN_IP)
    total += n
    for rx in _PHONE_RES:
        out, n = _count_sub(rx, _phone_sub, out, TOKEN_PHONE)
        total += n
    for rx in _ACCT_RES:
        out, n = _count_sub(rx, _acct_sub, out, TOKEN_ACCT)
        total += n
    return out, total


def assert_masked(text: Optional[str]) -> None:
    """Raise PIIError if `text` still contains something mask() would replace."""
    _, n = mask(text)
    if n:
        raise PIIError("text still contains %d unmasked PII item(s); call pii.mask() first" % n)
