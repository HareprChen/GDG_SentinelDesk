"""Streamlit console skeleton for SentinelDesk."""

from dataclasses import replace
from pathlib import Path

import streamlit as st

from src import classifier, gate, offline, retriever
from src.console import (PRIORITY_OPTIONS, QUEUE_OPTIONS, TYPE_OPTIONS,
                         load_holdout_escalation_summary, session_escalation_summary,
                         threshold_preview, ticket_summary)
from src.interfaces import Thresholds
from src.pipeline import run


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
    submitted = st.form_submit_button("Submit ticket", use_container_width=True)

if submitted:
    if not body.strip():
        st.warning("Enter a ticket body before submitting.")
    else:
        with st.spinner("Running SentinelDesk..."):
            result = run(subject or None, body)
        st.session_state.ticket_results.append(result)
        st.session_state.latest_ticket_result = result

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
    if view["draft"]:
        st.write(view["draft"])
        if view["cited_ids"]:
            st.caption("Cited tickets: %s" % ", ".join(view["cited_ids"]))
    else:
        st.info(view["draft_note"] or "Draft withheld")

    st.caption(view["caveat"])

st.divider()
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
    st.info("No scored holdout report found. Run `python3 -m eval.run_e2e predict` and then "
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
