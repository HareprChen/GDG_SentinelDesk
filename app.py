"""Streamlit console skeleton for SentinelDesk."""

from dataclasses import replace
from pathlib import Path
import re

import streamlit as st

from src import offline

offline.apply()  # before the model modules load, so cached model libraries stay off the network

from src import classifier, gate, generator, retriever  # noqa: E402
from src.console import (  # noqa: E402
    PRIORITY_OPTIONS, QUEUE_OPTIONS, TYPE_OPTIONS, cited_draft_markdown,
    load_holdout_escalation_summary, session_escalation_summary, session_outage_groups,
    threshold_preview, ticket_summary,
)
from src.interfaces import Thresholds  # noqa: E402
from src.pipeline import run  # noqa: E402


def insert_ask_details_template(language):
    """S4-D1: the operator asked for the fixed, fact-free ask-for-details text."""
    st.session_state.reply_editor = generator.ask_details_template(language)


st.set_page_config(page_title="SentinelDesk", page_icon="SD", layout="wide")
st.title("SentinelDesk")
st.caption("Paste an incoming support ticket to run triage and the escalation gate.")
if offline.enabled():
    st.info("Offline mode is enabled. No dataset downloads or external model calls will be made.")
if not classifier.MODEL_PATH.is_file():
    st.warning("Pre-trained triage artifact is unavailable; the pipeline's development fallback "
               "is active. Prepare artifacts before relying on live triage.")
index_path = getattr(retriever, "INDEX_PATH", None)
if index_path is None or not Path(index_path).is_file():
    st.warning("Pre-built retrieval index is unavailable; the pipeline's development retrieval "
               "fallback is active.")
with st.sidebar:
    st.subheader("Judge threshold preview")
    st.caption("Demo-only preview. Evaluation and session metrics keep the fixed pipeline thresholds.")
    tau_confidence = st.slider(
        "Confidence threshold", min_value=0.0, max_value=1.0,
        value=gate.CONF_FLOOR, step=0.01, format="%.2f", key="preview_tau_confidence",
    )
    tau_retrieval = st.slider(
        "Similarity threshold", min_value=0.0, max_value=1.0,
        value=gate.RETRIEVAL_FLOOR, step=0.01, format="%.2f", key="preview_tau_retrieval",
    )
st.session_state.setdefault("ticket_results", [])
st.session_state.setdefault("latest_ticket_result", None)

with st.form("ticket_form"):
    subject = st.text_input("Subject (optional)", placeholder="e.g. VPN outage")
    body = st.text_area(
        "Ticket body",
        height=180,
        placeholder="Paste the customer's ticket body here...",
    )
    reply_language = st.selectbox(
        "Reply language", ("Detect automatically", "English", "German"),
        help="Choose a language if the ticket is mixed or automatic detection is uncertain.",
    )
    submitted = st.form_submit_button("Submit ticket", use_container_width=True)

if submitted:
    if not body.strip():
        st.warning("Enter a ticket body before submitting.")
    else:
        with st.spinner("Running SentinelDesk..."):
            language_override = {"English": "en", "German": "de"}.get(reply_language)
            result = run(subject or None, body, language_override=language_override)
        st.session_state.ticket_results.append(result)
        st.session_state.latest_ticket_result = result
        st.session_state.latest_reply_language = language_override
        st.session_state.pop("reply_editor", None)

if st.session_state.latest_ticket_result is not None:
    result = st.session_state.latest_ticket_result
    preview_decision = threshold_preview(
        result, Thresholds(tau_confidence=tau_confidence, tau_retrieval=tau_retrieval))
    preview_result = replace(result, gate=preview_decision)
    predicted = ticket_summary(preview_result)
    st.subheader("Operator triage review")
    st.caption("Overrides affect the displayed labels only. They are not saved and do not "
               "change the pipeline decision. The sidebar threshold preview changes the badge "
               "and reasons only; it does not rerun the ticket or alter session/evaluation metrics.")
    override_cols = st.columns(3)
    options_by_field = {
        "type": (predicted["type"],) + tuple(
            item for item in TYPE_OPTIONS if item != predicted["type"]),
        "queue": (predicted["queue"],) + tuple(
            item for item in QUEUE_OPTIONS if item != predicted["queue"]),
        "priority": (predicted["priority"],) + tuple(
            item for item in PRIORITY_OPTIONS if item != predicted["priority"]),
    }
    selected = {}
    for column, field, label in zip(
            override_cols, ("type", "queue", "priority"),
            ("Type", "Queue", "Priority")):
        selected[field] = column.selectbox(
            "Override " + label.lower(),
            options_by_field[field],
            # One key per submitted ticket: reusing a key let the browser keep showing the
            # previous ticket's selection while the server used the new prediction.
            key="override_%s_%d" % (field, len(st.session_state.ticket_results)),
            format_func=lambda value: value or "Unavailable",
        )
    overrides = {
        field: value for field, value in selected.items()
        if value and value != predicted["predicted"][field]
    }
    view = ticket_summary(preview_result, overrides=overrides)
    if view["status"] == "Auto-Draft Ready":
        st.success("Auto-Draft Ready")
    else:
        st.error("Escalate to On-Call Engineer")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Subject", view["subject"])
    col2.metric("Type", view["type"] or "Unavailable")
    col3.metric("Queue", view["queue"] or "Unavailable")
    col4.metric("Priority", view["priority"] or "Unavailable")
    if view["overrides"]:
        st.caption("Display overrides applied: " + ", ".join(
            "%s: %s -> %s" % (field, view["predicted"][field], value)
            for field, value in view["overrides"].items()))

    if view["reasons"]:
        st.markdown("**Escalation reasons**")
        for reason in view["reasons"]:
            st.write("- **%s:** %s" % (reason["code"], reason["message"]))

    st.markdown("**Confidence**")
    confidence_cols = st.columns(4)
    for column, key, label in zip(
            confidence_cols, ("type", "queue", "priority", "overall"),
            ("Type", "Queue", "Priority", "Overall")):
        score = view["confidence"].get(key)
        column.metric(label, "%.1f%%" % (score * 100) if score is not None else "Unavailable")

    st.caption("Detected language: %s" % (view["language"] or "unknown"))
    language_conf = view["language_confidence"]
    if language_conf is not None:
        st.caption("Language detection confidence: %.1f%%" % (language_conf * 100))
    chosen_language = st.session_state.get("latest_reply_language")
    if chosen_language:
        st.caption("Reply language selected by operator: %s" % chosen_language)
    elif view["language"] == "unknown":
        st.warning("Language is unclear. Select English or German above and submit again. "
                   "Automatic drafting uses English when detection is uncertain.")
    st.metric("Total latency", "%.1f ms" % view["latency_ms"])
    timing_rows = [
        {"Step": step.replace("_", " ").title(),
         "Time": "%.2f ms" % duration if duration > 0 else "Not run"}
        for step, duration in view["timings_ms"].items()
    ]
    timing_rows.append({"Step": "End to end", "Time": "%.2f ms" % view["latency_ms"]})
    st.markdown("**Per-step latency**")
    st.table(timing_rows)

    st.subheader("Retrieved precedents")
    if view["precedents"]:
        st.table([
            {
                "Ticket ID": precedent["ticket_id"],
                "Similarity": "%.1f%%" % (precedent["similarity"] * 100),
                "Snippet": precedent["snippet"],
            }
            for precedent in view["precedents"]
        ])
    else:
        st.info("No precedents were retrieved.")

    st.subheader("Generated draft")
    st.caption("Draft, not sent. Review the reply and its cited evidence before using it.")
    if view["draft"]:
        st.markdown(cited_draft_markdown(view["draft"], view["cited_ids"]))
        if view["cited_ids"]:
            st.caption("Click a cited ticket ID to jump to its full historical answer.")
            st.markdown("**Cited ticket resolutions**")
            for ticket_id in view["cited_ids"]:
                if not isinstance(ticket_id, str) or not re.fullmatch(r"TKT-\d{5}", ticket_id):
                    continue
                st.markdown(
                    '<span id="past-answer-%s"></span>' % ticket_id,
                    unsafe_allow_html=True,
                )
                st.markdown("#### %s" % ticket_id)
                answer = view["cited_answers"].get(ticket_id)
                if answer:
                    st.text(answer)
                else:
                    st.info("No historical answer is available for this ticket in kb_train.")
    elif view["model_down"]:
        # FR-C7: triage, badge and precedents above stay valid; only the draft is missing.
        st.warning("No draft available: model unavailable. Write the reply yourself; the "
                   "triage, escalation decision and precedents above are unaffected.")
        for note in view["draft_notes"]:
            st.caption("%s: %s" % (note["code"], note["message"]))
        st.button("Insert ask-for-details template", on_click=insert_ask_details_template,
                  args=(chosen_language or view["language"],))
        st.text_area("Your reply (not sent from here)", key="reply_editor", height=140)
    else:
        st.info(view["draft_note"] or "Draft withheld")

    st.caption(view["caveat"])

st.divider()
for outage in session_outage_groups(st.session_state.ticket_results):
    st.warning(
        "Potential Major Incident Outage: %d tickets classified as Incidents share "
        "top precedent %s in this session. Confirm manually; ticket timestamps are "
        "unavailable, so this is not a time-window alert."
        % (outage["count"], outage["precedent_id"])
    )

st.subheader("Escalation share")
session = session_escalation_summary(st.session_state.ticket_results)
if session["n_tickets"]:
    total_col, escalated_col, share_col = st.columns(3)
    total_col.metric("Tickets this session", session["n_tickets"])
    escalated_col.metric("Escalated", session["n_escalated"])
    share_col.metric("Session escalation share", "%.1f%%" % (session["share"] * 100))
    st.markdown("**Session share by rule**")
    st.table([
        {"Rule": reason, "Share": "%.1f%%" % (share * 100)}
        for reason, share in session["share_by_reason"].items()
    ] or [{"Rule": "No escalations", "Share": "0.0%"}])
    st.markdown("**Escalated tickets by reason and queue**")
    if session["groups"]:
        st.table([
            {"Reason": row["reason"], "Queue": row["queue"], "Tickets": row["count"]}
            for row in session["groups"]
        ])
    else:
        st.info("No escalated tickets in this session.")
else:
    st.info("Submit tickets to build session escalation metrics.")

st.markdown("**Holdout evaluation share**")
holdout = load_holdout_escalation_summary()
if holdout is None:
    st.info("No usable scored holdout report found (missing, invalid, or generated with stubs). "
            "Run `python3 -m eval.run_e2e predict` and then "
            "`python3 -m eval.run_e2e score` to make holdout shares available.")
else:
    total_col, true_col = st.columns(2)
    total_col.metric("Predicted holdout escalation share",
                     "%.1f%% (%d tickets)" % (holdout["share"] * 100, holdout["n_tickets"]))
    true_col.metric("True-label GR1 share",
                    "%.1f%%" % (holdout["true_gr1_share"] * 100))
    st.table([
        {"Rule": reason, "Share": "%.1f%%" % (share * 100)}
        for reason, share in holdout["share_by_reason"].items()
    ] or [{"Rule": "No escalations", "Share": "0.0%"}])
