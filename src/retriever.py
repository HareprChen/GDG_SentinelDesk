"""STUB retriever module. Owner: Stream 3 (Retrieval). Issues: #13, #14, #15. Interface: #2.
produced-by: architect-worker | issue: #2 | date: 2026-11-21
Stream 3 replaces the STUB body. Real version indexes kb_train ONLY and loads from disk.
Fake ids below are NOT real kb ids.
"""
from .data import clean
from .interfaces import Precedent, RetrievalResult


def retrieve(text: str, k: int = 5) -> RetrievalResult:
    """STUB. `text` is data.ticket_text(subject, body). Returns up to k (max 5) precedents, best
    first, with snippet/answer already cleaned. gr3=True means "no close precedent".
    Raises only on a real index error."""
    if not clean(text):
        return RetrievalResult(results=[], gr3=True, gr3_reason="STUB: empty text, no precedent")
    k = max(0, min(int(k), 5))
    fake = [Precedent(ticket_id="TKT-%05d" % (i + 1), similarity=round(0.80 - 0.05 * i, 2),
                      snippet="STUB snippet %d: please send more details." % (i + 1),
                      answer="STUB answer %d: please send more details about the problem." % (i + 1))
            for i in range(3)]
    return RetrievalResult(results=fake[:k], gr3=False, gr3_reason="")
