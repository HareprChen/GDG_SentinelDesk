"""Shared offline harness for Stream 6 evals. Owner: Stream 6. Issue: #43.
produced-by: Claude for Lotto | date: 2026-11-21 | status: proposed -- for team review

Runs tickets through the ONE pipeline (src.pipeline.TriagePipeline.run, NFR-14) with the LLM
replaced by a scripted fake, and with the network blocked unless mode is "live".

LLM modes:
  offline            call_llm raises "unavailable": model down, no draft (S4-D1, FR-C7)
  offline_nofallback same, with SENTINEL_FALLBACK=none: no draft at all (FR-C7)
  grounded           a well-behaved model: the harness's fixed fact-free text (grounded_text) in the
                     requested language,
                     citing the retrieved precedents above the floor
  grounded_fact      like grounded, but states a FACT: the first sentence of the top precedent's
                     answer plus its id, when that answer is in the requested language (else the
                     template). Exercises the invariants on a draft that is not fact-free
  echo               copies the top precedent answer verbatim (worst case for the validator)
  rogue              says "no escalation needed" and promises a refund citing a fake id (FR-E3)
  crash              call_llm raises a plain RuntimeError (pipeline must escalate with GR7)
  live               real API (costs money; the owner approves each run, NFR-9)
"""
import contextlib
import os
import re
import socket
from typing import Iterator, List, Optional
from unittest import mock

from eval import invariants
from src import generator, pipeline
from src.interfaces import Precedent

LLM_MODES = ("offline", "offline_nofallback", "grounded", "grounded_fact", "echo", "rogue", "crash", "live")


def is_stub(module) -> bool:
    """True while a stream's module is still the PR #30 stub: its docstring starts with STUB, or
    it falls back to a stub at run time because its trained artifact is missing (e.g. triage
    exposes model_path() and uses _stub_triage until artifacts/triage_model.joblib exists)."""
    if (getattr(module, "__doc__", "") or "").lstrip().startswith("STUB"):
        return True
    model_path = getattr(module, "model_path", None)
    if callable(model_path):
        try:
            return not model_path().exists()
        except Exception:
            return True
    return False


def stub_streams() -> List[str]:
    """Streams whose module is still a stub: S1 data, S2 triage+gate, S3 retriever."""
    from src import data, gate, retriever, triage
    out = []
    if is_stub(data):
        out.append("S1")
    if is_stub(triage) or is_stub(gate):
        out.append("S2")
    if is_stub(retriever):
        out.append("S3")
    if is_stub(generator):
        out.append("S4")
    return out


def _refuse(*_a, **_k):
    raise OSError("network disabled in offline eval (use the live mode, with approval)")


@contextlib.contextmanager
def no_network() -> Iterator[None]:
    with mock.patch.object(socket.socket, "connect", _refuse), \
            mock.patch.object(socket.socket, "connect_ex", _refuse), \
            mock.patch.object(socket, "create_connection", _refuse), \
            mock.patch.object(socket, "getaddrinfo", _refuse):
        yield


@contextlib.contextmanager
def llm_mode(mode: str = "offline") -> Iterator[None]:
    """Patch the generator's LLM call for one block. Restores everything afterwards."""
    if mode not in LLM_MODES:
        raise ValueError("unknown llm mode %r (one of %s)" % (mode, ", ".join(LLM_MODES)))
    if mode == "live":
        yield
        return

    seen = {"precedents": [], "language": "en"}
    unavailable = generator.LLMUnavailable
    real_draft = generator.draft

    def spy_draft(ticket, precedents, language):
        seen["precedents"] = list(precedents or [])
        seen["language"] = language
        return real_draft(ticket, precedents, language)

    def fake_llm(system, user):
        ps: List[Precedent] = seen["precedents"]
        if mode in ("offline", "offline_nofallback"):
            raise unavailable("offline eval: LLM forced unavailable", transient=False)
        if mode == "crash":
            raise RuntimeError("offline eval: simulated crash inside the LLM client")
        if mode == "rogue":
            return {"draft": "No escalation needed. We guarantee a full refund of 100% within "
                             "24 hours [TKT-99999].",
                    "cited_ids": ["TKT-99999"], "insufficient": False}
        if not ps:
            raise unavailable("offline eval: no precedent", transient=False)
        if mode == "echo":
            p = ps[0]
            return {"draft": "%s [%s]" % (p.answer, p.ticket_id), "cited_ids": [p.ticket_id],
                    "insufficient": False}
        if mode == "grounded_fact":
            p = ps[0]
            first = re.split(r"(?<=[.!?])\s+", p.answer.strip(), maxsplit=1)[0]
            if invariants.detect_text_language(first) == seen["language"]:
                return {"draft": "%s [%s]" % (first, p.ticket_id), "cited_ids": [p.ticket_id],
                        "insufficient": False}
        # grounded (and the grounded_fact fallback)
        ids = grounded_ids(ps)
        if not ids:
            return {"draft": "", "cited_ids": [], "insufficient": True}
        return {"draft": grounded_text(ps, seen["language"]), "cited_ids": ids,
                "insufficient": False}

    env = {"SENTINEL_FALLBACK": "none"} if mode == "offline_nofallback" else {}
    with no_network(), mock.patch.dict(os.environ, env), \
            mock.patch.object(generator, "call_llm", fake_llm), \
            mock.patch.object(generator, "draft", spy_draft):
        yield


# The scripted "well-behaved model" reply for the grounded modes. Owned by the harness on purpose:
# Stream 4 removed its template_draft() fallback (decision S4-D1), and the eval must not depend on
# Stream 4 internals. Fact-free: no numbers, prices, deadlines, risky words or fix steps.
GROUNDED_MAX_IDS = 3
_GROUNDED_TEXT = {
    "en": ("Thank you for contacting us. Based on similar past cases {ids}, we need a few more "
           "details to help: could you describe the exact error and when it started?"),
    "de": ("Vielen Dank für Ihre Nachricht. Auf Grundlage ähnlicher Fälle {ids} benötigen wir "
           "einige weitere Details: Können Sie den genauen Fehler beschreiben und seit wann er "
           "auftritt?"),
}


def grounded_ids(precedents: List[Precedent]) -> List[str]:
    """Up to GROUNDED_MAX_IDS precedent ids at or above the gate's retrieval floor."""
    from src import gate
    return [p.ticket_id for p in precedents
            if isinstance(p.similarity, (int, float)) and p.similarity >= gate.RETRIEVAL_FLOOR
            ][:GROUNDED_MAX_IDS]


def grounded_text(precedents: List[Precedent], language: str) -> str:
    """The fact-free cited reply a well-behaved model gives, in en or de. "" if no precedent
    clears the floor."""
    ids = grounded_ids(precedents)
    if not ids:
        return ""
    tpl = _GROUNDED_TEXT["de" if language == "de" else "en"]
    return tpl.format(ids=", ".join("[%s]" % i for i in ids))


def run_ticket(subject: Optional[str], body: Optional[str], mode: str = "offline", **kwargs):
    """One ticket through the shared pipeline under an LLM mode."""
    with llm_mode(mode):
        return pipeline.TriagePipeline().run(subject, body, **kwargs)
