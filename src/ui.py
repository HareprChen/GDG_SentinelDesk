"""Presentation helpers for the Streamlit console: CSS and small HTML snippets.

Everything here only formats values the pipeline already produced. Every string that can come
from a ticket, the model or the dataset goes through ``html.escape`` before it reaches the page.
"""

import html
from typing import Iterable, Optional

RULE_LABELS = {
    "GR1": "High-priority incident",
    "GR2": "Low model confidence",
    "GR3": "Weak precedent match",
    "GR4": "Unsupported request",
    "GR5": "Draft failed validation",
    "GR6": "Too little text",
    "GR7": "System error",
    "GR8": "Possible prompt injection",
}

LANGUAGE_LABELS = {"en": "English", "de": "German", "unknown": "Unknown"}

PRIORITY_TONES = {"high": "red", "medium": "amber", "low": "green"}

CSS = """
<style>
:root {
  --sd-ink: #0f172a;
  --sd-muted: #64748b;
  --sd-line: #e2e8f0;
  --sd-card: #ffffff;
  --sd-brand: #4f46e5;
  --sd-brand-2: #0ea5e9;
}
#MainMenu, footer, [data-testid="stDecoration"] { visibility: hidden; }
.block-container { padding-top: 2rem; padding-bottom: 4rem; max-width: 1200px; }

/* Hero */
.sd-hero {
  background: linear-gradient(120deg, #312e81 0%, #4f46e5 45%, #0ea5e9 100%);
  border-radius: 20px; padding: 28px 32px; color: #fff; margin-bottom: 1.25rem;
  box-shadow: 0 18px 40px -24px rgba(49, 46, 129, .8);
}
.sd-hero .sd-title { color: #fff; font-size: 2.1rem; font-weight: 800; margin: 0; padding: 0; line-height: 1.2;
  letter-spacing: -.02em; }
.sd-hero p { color: rgba(255,255,255,.88); margin: .35rem 0 1rem; font-size: 1.02rem; }
.sd-hero .sd-chip { background: rgba(255,255,255,.16); color: #fff;
  border: 1px solid rgba(255,255,255,.28); }

/* Chips and badges */
.sd-chip { display: inline-flex; align-items: center; gap: 6px; padding: 4px 11px;
  border-radius: 999px; font-size: .8rem; font-weight: 600; margin: 0 6px 6px 0;
  background: #f1f5f9; color: #334155; border: 1px solid var(--sd-line); }
.sd-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.sd-tone-green { background: #ecfdf5; color: #047857; border-color: #a7f3d0; }
.sd-tone-amber { background: #fffbeb; color: #b45309; border-color: #fde68a; }
.sd-tone-red { background: #fef2f2; color: #b91c1c; border-color: #fecaca; }
.sd-tone-blue { background: #eef2ff; color: #4338ca; border-color: #c7d2fe; }
.sd-tone-green .sd-dot { background: #10b981; }
.sd-tone-amber .sd-dot { background: #f59e0b; }
.sd-tone-red .sd-dot { background: #ef4444; }
.sd-tone-blue .sd-dot { background: #6366f1; }

/* Section titles */
.sd-eyebrow { text-transform: uppercase; letter-spacing: .08em; font-size: .72rem;
  font-weight: 700; color: var(--sd-muted); margin: .2rem 0 .5rem; }


.sd-ticket-subject { font-size: 1.15rem; font-weight: 700; color: var(--sd-ink); margin: .2rem 0 .6rem; }
.sd-ticket-subject span { font-size: .72rem; font-weight: 700; text-transform: uppercase; letter-spacing: .08em; color: var(--sd-muted); margin-right: 10px; }

/* Reason list */
.sd-reason { display: flex; gap: 12px; align-items: flex-start; padding: 10px 14px;
  border: 1px solid #fecaca; background: #fffafa; border-radius: 12px; margin-bottom: 8px; }
.sd-code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: .78rem;
  font-weight: 700; background: #fee2e2; color: #b91c1c; border-radius: 6px; padding: 2px 7px;
  white-space: nowrap; }
.sd-reason b { color: var(--sd-ink); }
.sd-reason span.msg { color: #475569; font-size: .9rem; }

/* Confidence bars */
.sd-bar-row { display: grid; grid-template-columns: 90px 1fr 56px; align-items: center;
  gap: 10px; margin: 6px 0; font-size: .88rem; color: #334155; }
.sd-bar { height: 8px; background: #eef2f7; border-radius: 999px; overflow: hidden; }
.sd-bar > div { height: 100%; border-radius: 999px;
  background: linear-gradient(90deg, var(--sd-brand), var(--sd-brand-2)); }
.sd-bar-row .val { text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }

/* Precedent cards */
.sd-prec { border: 1px solid var(--sd-line); border-radius: 14px; padding: 14px 16px;
  margin-bottom: 10px; background: var(--sd-card); }
.sd-prec-head { display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 6px; }
.sd-prec-id { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-weight: 700;
  color: var(--sd-brand); }
.sd-prec-text { color: #475569; font-size: .9rem; line-height: 1.5; }

/* Streamlit widgets */
[data-testid="stMetric"] { background: var(--sd-card); border: 1px solid var(--sd-line);
  border-radius: 14px; padding: 12px 16px; }
[data-testid="stMetricLabel"] p { color: var(--sd-muted); font-weight: 600; font-size: .8rem;
  text-transform: uppercase; letter-spacing: .05em; }
[data-testid="stMetricValue"] { font-size: 1.35rem; font-weight: 700; color: var(--sd-ink); }
[data-testid="stForm"] { background: var(--sd-card); border: 1px solid var(--sd-line);
  border-radius: 18px; padding: 1.25rem 1.4rem; box-shadow: 0 8px 24px -20px rgba(15,23,42,.5); }
[data-testid="stFormSubmitButton"] button { background: linear-gradient(90deg, #4f46e5, #0ea5e9);
  color: #fff; border: 0; font-weight: 700; padding: .6rem 0; border-radius: 12px; }
[data-testid="stFormSubmitButton"] button:hover { filter: brightness(1.06); color: #fff; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 16px; }
[data-testid="stTable"] table { border-radius: 12px; overflow: hidden; font-size: .88rem; }
[data-testid="stTable"] th { background: #f8fafc; color: var(--sd-muted); font-weight: 700; }
[data-testid="stSidebar"] { background: #0f172a; }
[data-testid="stSidebar"] * { color: #e2e8f0; }
[data-testid="stSidebar"] .sd-chip { background: rgba(255,255,255,.06);
  border-color: rgba(255,255,255,.14); color: #e2e8f0; }
[data-testid="stSidebar"] .sd-eyebrow { color: #94a3b8; }
.stTabs [data-baseweb="tab-list"] { gap: 4px; }
.stTabs [data-baseweb="tab"] { font-weight: 600; padding: 8px 14px; }
</style>
"""


def _e(value) -> str:
    return html.escape(str(value), quote=True)


def chip(text: str, tone: Optional[str] = None, dot: bool = False) -> str:
    tone_class = " sd-tone-%s" % tone if tone else ""
    dot_html = '<span class="sd-dot"></span>' if dot else ""
    return '<span class="sd-chip%s">%s%s</span>' % (tone_class, dot_html, _e(text))


def hero() -> str:
    chips = "".join(chip(text) for text in (
        "Calibrated triage", "Multilingual retrieval", "Grounded, cited drafts",
        "Human escalation gate"))
    return (
        '<div class="sd-hero"><div class="sd-title">SentinelDesk</div>'
        "<p>AI support-ticket triage that knows when to hand off to a person.</p>"
        "%s</div>" % chips
    )


def eyebrow(text: str) -> str:
    return '<div class="sd-eyebrow">%s</div>' % _e(text)


def status_list(items: Iterable[tuple]) -> str:
    """items: (label, ok) pairs for the sidebar system status."""
    return "".join(
        "<div>%s</div>" % chip(label, "green" if ok else "amber", dot=True)
        for label, ok in items
    )


def reasons_html(reasons: Iterable[dict]) -> str:
    rows = []
    for reason in reasons:
        code = reason["code"]
        label = RULE_LABELS.get(code, "Note")
        rows.append(
            '<div class="sd-reason"><span class="sd-code">%s</span><div><b>%s</b><br>'
            '<span class="msg">%s</span></div></div>' % (_e(code), _e(label), _e(reason["message"]))
        )
    return "".join(rows)


def label_chips(view: dict) -> str:
    priority = view.get("priority")
    parts = [
        chip(view.get("type") or "Type unavailable", "blue"),
        chip(view.get("queue") or "Queue unavailable"),
        chip("Priority: %s" % (priority or "unavailable"), PRIORITY_TONES.get(priority), dot=True),
    ]
    language = view.get("language")
    if language:
        parts.append(chip("Language: %s" % LANGUAGE_LABELS.get(language, language)))
    return "".join(parts)


def confidence_bars(confidence: dict) -> str:
    rows = []
    for key, label in (("type", "Type"), ("queue", "Queue"), ("priority", "Priority"),
                       ("overall", "Overall")):
        score = confidence.get(key)
        if score is None:
            rows.append('<div class="sd-bar-row"><span>%s</span><div class="sd-bar"></div>'
                        '<span class="val">n/a</span></div>' % label)
            continue
        pct = max(0.0, min(1.0, float(score))) * 100
        rows.append(
            '<div class="sd-bar-row"><span>%s</span><div class="sd-bar"><div style="width:%.1f%%">'
            '</div></div><span class="val">%.0f%%</span></div>' % (label, pct, pct)
        )
    return "".join(rows)


def precedent_card(precedent: dict, rank: int) -> str:
    similarity = max(0.0, min(1.0, float(precedent["similarity"])))
    tone = "green" if similarity >= 0.75 else "amber" if similarity >= 0.5 else "red"
    return (
        '<div class="sd-prec"><div class="sd-prec-head"><span class="sd-prec-id">#%d &middot; %s'
        "</span>%s</div>"
        '<div class="sd-bar" style="margin-bottom:8px"><div style="width:%.1f%%"></div></div>'
        '<div class="sd-prec-text">%s</div></div>' % (
            rank, _e(precedent["ticket_id"]), chip("%.0f%% match" % (similarity * 100), tone),
            similarity * 100, _e(precedent["snippet"]))
    )


def ticket_heading(subject: str) -> str:
    return '<div class="sd-ticket-subject"><span>Ticket</span>%s</div>' % _e(subject)
