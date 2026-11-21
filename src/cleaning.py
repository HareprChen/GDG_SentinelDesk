"""Precedent and draft cleaner (S4-1). Owner: Stream 4 (Grounded Reply & Safety). Issue: #17.
Runs on precedents BEFORE prompting and again on the draft AFTER validation.
Stdlib only, Python 3.9+.
"""
import dataclasses
import re
from typing import Optional

from .data import SCRUB_TOKENS
from .interfaces import Precedent

# Scrub tokens: the ONE shared list in data.SCRUB_TOKENS (Stream 1, incl. German ones such as
# <Tel-Nummer>, <Kontonummer>) plus <address>, [Name] and HTML line breaks (issue #41).
_SCRUB_RE = re.compile(
    r"<\s*(?:%s)\s*>|\[\s*name\s*\]|<\s*/?\s*br\s*/?\s*>"
    % "|".join(re.escape(t) for t in SCRUB_TOKENS + ("address",)), re.I)
_LITERAL_NL = "\\n"          # the two characters backslash + n
_SPACES_RE = re.compile(r"[ \t]+")
_SPACE_BEFORE_PUNCT_RE = re.compile(r"[ \t]+([,.;:!?])")
_MANY_NL_RE = re.compile(r"\n{3,}")


def clean_text(text: Optional[str]) -> str:
    """Remove scrub tokens, turn literal backslash-n into real newlines, collapse spaces.
    None -> "". Keeps real line breaks (max one blank line). Never raises."""
    if not text:
        return ""
    out = text.replace("\r\n", "\n").replace(_LITERAL_NL, "\n")
    out = _SCRUB_RE.sub(" ", out)
    out = _SPACES_RE.sub(" ", out)
    out = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", out)
    out = "\n".join(line.strip() for line in out.split("\n"))
    out = _MANY_NL_RE.sub("\n\n", out)
    return out.strip()


def clean_precedent(p: Precedent) -> Optional[Precedent]:
    """Cleaned copy of a precedent, or None if its answer is empty after cleaning."""
    answer = clean_text(p.answer)
    if not answer:
        return None
    snippet = clean_text(p.snippet) or answer[:160]
    return dataclasses.replace(p, answer=answer, snippet=snippet)


def clean_draft(text: Optional[str]) -> str:
    """Final pass over a validated draft before display: same scrub as precedents."""
    return clean_text(text)
