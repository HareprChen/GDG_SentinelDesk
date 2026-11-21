"""Shared text cleaner (issue #5, PRD FR-R3 / G7 / NV7).

One cleaner, used before display and before prompting: S3 retrieval snippets
and S4 prompts must both go through :func:`clean` so no scrub token
(``<name>``, ``<tel_num>``, ``<acc_num>``, ``<email>``, ...), ``[Name]``,
``<br>`` or literal ``\\n`` ever reaches a screen or a prompt (G7: zero
placeholder tokens in 100 sampled outputs).

:func:`contains_placeholder` is the matching after-output regex check (NV7).
"""

from __future__ import annotations

import re

# <br>, <br/>, <br /> become whitespace (they mark line breaks in the data).
_BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)

# Literal backslash-n sequences stored as text (not real newlines).
_LITERAL_NEWLINE_RE = re.compile(r"(\\r)?\\n")

# PII scrub tokens / template slots: <name>, <Name>, <tel_num>, <acc_num>,
# <email>, <order_num>, ... — any single angle-bracketed word-like token.
_ANGLE_TOKEN_RE = re.compile(r"<[A-Za-z][A-Za-z0-9_]*>")

# Bracketed template slots: [Name], [name], [NAME].
_BRACKET_TOKEN_RE = re.compile(r"\[(?:name)\]", re.IGNORECASE)

# Tidy-up artifacts left by token removal.
_SPACE_BEFORE_PUNCT_RE = re.compile(r"\s+([,.;:!?])")
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")

# After-output check (NV7 / G7): any of these in a shown draft or snippet
# is a failure.
PLACEHOLDER_RE = re.compile(
    r"<[A-Za-z][A-Za-z0-9_]*\s*/?>"  # <name>, <tel_num>, <br>, <br/>
    r"|\[(?:name)\]"                 # [Name]
    r"|\\n",                         # literal \n
    re.IGNORECASE,
)


def clean(text: str | None) -> str:
    """Clean ticket/answer text for display and prompting.

    Strips scrub tokens, ``[Name]``, ``<br>`` and literal ``\\n``, then
    normalises the whitespace artifacts the removals leave behind.
    Accepts ``None`` (null subjects) and returns ``""``.
    """
    if text is None:
        return ""
    text = str(text)
    text = _BR_RE.sub("\n", text)
    text = _LITERAL_NEWLINE_RE.sub("\n", text)
    text = _ANGLE_TOKEN_RE.sub("", text)
    text = _BRACKET_TOKEN_RE.sub("", text)
    text = _SPACE_BEFORE_PUNCT_RE.sub(r"\1", text)
    text = _MULTI_SPACE_RE.sub(" ", text)
    text = _MULTI_NEWLINE_RE.sub("\n\n", text)
    return text.strip()


def contains_placeholder(text: str | None) -> bool:
    """True if a scrub token, ``[Name]``, ``<br>`` or literal ``\\n`` remains."""
    if text is None:
        return False
    return bool(PLACEHOLDER_RE.search(str(text)))


def check_sample(sample_size: int = 100, random_state: int = 42) -> dict:
    """G7 check: clean ``sample_size`` kb_train answers, count leftovers.

    Returns a report dict; ``placeholder_count`` must be zero.
    """
    import pandas as pd

    kb_train = pd.read_csv("data/processed/kb_train.csv")
    answers = kb_train["answer"].dropna()
    sample = answers.sample(n=min(sample_size, len(answers)), random_state=random_state)

    dirty_before = sum(contains_placeholder(a) for a in sample)
    cleaned = [clean(a) for a in sample]
    dirty_after = sum(contains_placeholder(c) for c in cleaned)

    return {
        "sample_size": len(sample),
        "with_placeholder_before_clean": int(dirty_before),
        "placeholder_count_after_clean": int(dirty_after),
        "g7_pass": dirty_after == 0,
    }


def main() -> None:
    import json

    print(json.dumps(check_sample(), indent=2))


if __name__ == "__main__":
    main()
