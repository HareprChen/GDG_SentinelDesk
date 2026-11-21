"""Triage module. Owner: Stream 2 (Triage & Gate). Issues: #8, #9, #10, #11. Interface: #2.
triage() uses the trained classifier (src/classifier.py) when its model file exists, else a STUB.
Inputs are subject and body ONLY (FR-T2). Never reads the dataset's `language` column.
"""
import re
import time
from typing import Optional, Tuple

from .data import clean, ticket_text
from .interfaces import LANG_DE, LANG_EN, LANG_UNKNOWN, TriageResult

# ---- Language detection (#10; FR-G4, NFR-4, ST6, G5) -----------------------------------------
# Reads the ticket TEXT only, never the dataset's `language` column (wrong in about 1 in 8 rows).
# Returns only "en", "de" or "unknown"; "unknown" when unsure, so the operator can pick
# (language_override) and the generator falls back to English.
# Primary: lingua-language-detector (PRD ST6, team-approved, pinned in requirements.txt). It also
# knows a few other European languages, ONLY so a Portuguese, Spanish or French ticket comes back
# "unknown" instead of being forced into English (kb_train holds 8 such tickets; judges may paste
# more). Fallback: the word list below, used only if lingua is not installed, so the demo never
# dies on a missing package. LANG_BACKEND says which one is live.
try:  # optional import: the fallback keeps every test and the demo working without it
    from lingua import Language, LanguageDetectorBuilder
    _LINGUA_CODES = {Language.ENGLISH: LANG_EN, Language.GERMAN: LANG_DE}
    # The en/de decision uses a detector that knows only those two (best on short text).
    _LINGUA = LanguageDetectorBuilder.from_languages(*_LINGUA_CODES).build()
    # A second detector only answers "is this clearly ANOTHER language?". Kept separate because
    # adding languages to the first one makes short English ("Invoice") read as unsure.
    _LINGUA_WIDE = LanguageDetectorBuilder.from_languages(
        *_LINGUA_CODES, Language.PORTUGUESE, Language.SPANISH, Language.FRENCH,
        Language.ITALIAN, Language.DUTCH, Language.POLISH).build()
except Exception:  # ImportError, or a broken native wheel
    _LINGUA = _LINGUA_WIDE = None
LANG_BACKEND = "lingua" if _LINGUA is not None else "wordlist"
LINGUA_CONF_FLOOR = 0.75  # lingua's top share below this -> "unknown". Ambiguous tickets
                          # ("VPN Problem", "Reset password") score 0.6-0.7. kb_train check: see
                          # docs/foundation/systems/triage.md (G5).
OTHER_LANG_FLOOR = 0.9    # the wide detector must be this sure of a non-en/de language.

# Word-list fallback, stdlib only. The lists hold only words that are common in one language and
# rare in the other: words shared by both (problem, system, team, login, update, error, was,
# also...) are left out on purpose.
_EN_WORDS = frozenset("""
the and is are was were be been have has had not this that these those with for from your you
our we they it its can cannot could would should please thank thanks hello hi dear regards
issue working works work does doesn't don't isn't can't won't help need able since when what
which there here after before about into because but or if of to on at by my me us any some
just still been being get got how why who where access password new customer
""".split())
_DE_WORDS = frozenset("""
der die das den dem des und ist sind nicht kein keine keinen ich wir sie es ein eine einen
einem einer mit für von zu zum zur auf bei nach seit wenn dass oder aber auch noch nur schon
bitte danke vielen hallo sehr geehrte geehrter grüßen grüße freundlichen gruß können kann
könnten konnte funktioniert funktionieren geht gehen fehler hilfe brauchen benötigen unser
unsere unseren uns ihr ihre ihnen mein meine mich mir wird werden wurde haben hatte habe sein
waren wie warum wo welche diese dieser dieses heute morgen leider zugang anmeldung passwort
konto rechnung kunden dienst seite
""".split())
_WORD_RE = re.compile(r"[a-zäöüß']+")
_DE_CHARS_RE = re.compile(r"[äöüß]")
MIN_LANG_EVIDENCE = 3    # PLACEHOLDER: hits needed for full confidence; check on kb_train (G5).
LANG_CONF_FLOOR = 0.5    # PLACEHOLDER: below this the word list says "unknown" (operator picks).


def detect_language(text: Optional[str]) -> Tuple[str, float]:
    """Returns (code, confidence); code in {"en", "de", "unknown"}; confidence 0..1. Text only.
    Never raises: None, NaN, "" or text with no letters give ("unknown", 0.0). Uses lingua when
    installed, else the word list; if lingua errors at run time, falls back to the word list."""
    cleaned = clean(text)
    if not _WORD_RE.search(cleaned.lower()):
        return LANG_UNKNOWN, 0.0
    if _LINGUA is not None:
        try:
            return _detect_lingua(cleaned)
        except Exception:
            pass
    return _detect_wordlist(cleaned)


def _detect_lingua(cleaned: str) -> Tuple[str, float]:
    wide = _LINGUA_WIDE.compute_language_confidence_values(cleaned)
    if wide and wide[0].language not in _LINGUA_CODES and wide[0].value >= OTHER_LANG_FLOOR:
        return LANG_UNKNOWN, 0.0               # clearly Portuguese, Spanish, French...: not en/de
    values = _LINGUA.compute_language_confidence_values(cleaned)
    if not values or values[0].value <= 0.0:
        return LANG_UNKNOWN, 0.0
    top = values[0]
    conf = round(float(top.value), 3)
    if conf < LINGUA_CONF_FLOOR:
        return LANG_UNKNOWN, conf
    code = _LINGUA_CODES[top.language]
    # Second opinion. lingua reads letter patterns, so an English ticket full of German product
    # names ("Smart-Gartenbewaesserung") can read as German. When the word list (function words
    # only) is confident of the OTHER language, say "unknown" and let the operator pick.
    wl_code, wl_conf = _detect_wordlist(cleaned)
    if wl_code in _LINGUA_CODES.values() and wl_code != code and wl_conf >= LINGUA_CONF_FLOOR:
        return LANG_UNKNOWN, round(min(conf, wl_conf) / 2, 3)
    return code, conf


def _detect_wordlist(cleaned: str) -> Tuple[str, float]:
    words = _WORD_RE.findall(cleaned.lower())
    en = sum(w in _EN_WORDS for w in words)
    de = sum(w in _DE_WORDS for w in words)
    de += min(2, len(_DE_CHARS_RE.findall(" ".join(words))))  # umlauts / ß: capped extra hint
    total = en + de
    if total == 0 or en == de:
        return LANG_UNKNOWN, 0.0
    code, top = (LANG_DE, de) if de > en else (LANG_EN, en)
    conf = round((top / total) * min(1.0, total / MIN_LANG_EVIDENCE), 3)
    if conf < LANG_CONF_FLOOR:
        return LANG_UNKNOWN, conf
    return code, conf


_MODEL = None          # cached classifier.TriageModel
_MODEL_FROM = None     # path it was loaded from


def model_path():
    """Where the trained model lives (classifier.MODEL_PATH; tests may point it elsewhere)."""
    from . import classifier
    return classifier.MODEL_PATH


def triage(subject: Optional[str], body: Optional[str]) -> TriageResult:
    """Real model when artifacts/triage_model.joblib exists (#8, trained on kb_train); otherwise
    the STUB below, for development before #3 lands. A model file that exists but fails to load
    RAISES, so the pipeline escalates with GR7 instead of quietly using fake numbers.
    subject None/""/whitespace/NaN is fine."""
    global _MODEL, _MODEL_FROM
    path = model_path()
    if path.exists():
        if _MODEL is None or _MODEL_FROM != path:
            from . import classifier
            _MODEL, _MODEL_FROM = classifier.load(path), path
        started = time.perf_counter()
        result = _MODEL.predict(subject, body)
        total_ms = (time.perf_counter() - started) * 1000
        return result.__class__(
            **dict(result.__dict__, classify_ms=max(0.0, total_ms - result.language_ms)))
    return _stub_triage(subject, body)


def _stub_triage(subject: Optional[str], body: Optional[str]) -> TriageResult:
    """STUB (fake values), used only while no trained model exists.
    Demo hook: body containing 'outage' or 'ausfall' returns high + Incident so GR1 can be seen."""
    text = ticket_text(subject, body)
    started = time.perf_counter()
    lang, lang_conf = detect_language(text)
    language_ms = (time.perf_counter() - started) * 1000
    started = time.perf_counter()
    low = text.lower()
    hot = "outage" in low or "ausfall" in low
    return TriageResult(
        type="Incident" if hot else "Request",
        queue="Technical Support",
        priority="high" if hot else "medium",
        conf_type=0.80, conf_queue=0.70, conf_priority=0.75, conf_overall=0.70,
        language=lang, language_conf=lang_conf,
        p_high=0.90 if hot else 0.20, p_incident=0.90 if hot else 0.10,
        language_ms=language_ms,
        classify_ms=(time.perf_counter() - started) * 1000)
