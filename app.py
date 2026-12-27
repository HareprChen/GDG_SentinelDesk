"""SentinelDesk operator console (Streamlit)."""

from dataclasses import replace
import os
import re

import streamlit as st

from src import offline

offline.apply()  # before the model modules load, so cached model libraries stay off the network

from src import classifier, gate, generator, retriever, ui  # noqa: E402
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


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def percent(value):
    return "%.1f%%" % (value * 100)


st.set_page_config(page_title="SentinelDesk", page_icon="🛡️", layout="wide")
html(ui.CSS)
html(ui.hero())

model_ready = classifier.MODEL_PATH.is_file()
index_ready = retriever.index_path().is_file()
if offline.enabled():
    st.info("Offline mode is enabled. No dataset downloads or external model calls will be made.")
if not model_ready:
    st.warning("Pre-trained triage artifact is unavailable; the pipeline's development fallback "
               "is active. Prepare artifacts before relying on live triage.")
if not index_ready:
    st.warning("Pre-built retrieval index is unavailable. Tickets will escalate without "
               "precedents or a draft until retrieval setup is complete.")

with st.sidebar:
    html(ui.eyebrow("System status"))
    html(ui.status_list((
        ("Triage model", model_ready),
        ("Retrieval index", index_ready),
        ("Gemini key", bool(os.environ.get("GEMINI_API_KEY", "").strip())),
        ("Online mode", not offline.enabled()),
    )))
    st.divider()
    html(ui.eyebrow("Gate threshold preview"))
    st.caption("Demo-only preview: moves the decision badge for the current ticket. Evaluation and "
               "session metrics keep the fixed pipeline thresholds.")
    tau_confidence = st.slider(
        "Confidence threshold", min_value=0.0, max_value=1.0,
        value=gate.CONF_FLOOR, step=0.01, format="%.2f", key="preview_tau_confidence",
    )
    tau_retrieval = st.slider(
        "Similarity threshold", min_value=0.0, max_value=1.0,
        value=gate.RETRIEVAL_FLOOR, step=0.01, format="%.2f", key="preview_tau_retrieval",
    )
    st.divider()
    html(ui.eyebrow("How it works"))
    st.caption("1. Classify type, queue and priority with calibrated confidence.  \n"
               "2. Retrieve similar resolved tickets (multilingual E5).  \n"
               "3. Escalation gate checks eight rules (GR1 to GR8).  \n"
               "4. If safe, Gemini drafts a reply that cites its sources.  \n"
               "Nothing is ever sent to a customer automatically.")

st.session_state.setdefault("ticket_results", [])
st.session_state.setdefault("latest_ticket_result", None)

html(ui.eyebrow("New ticket"))
with st.form("ticket_form"):
    subject_col, language_col = st.columns([2, 1])
    subject = subject_col.text_input("Subject (optional)", placeholder="e.g. VPN outage")
    reply_language = language_col.selectbox(
        "Reply language", ("Detect automatically", "English", "German"),
        help="Choose a language if the ticket is mixed or automatic detection is uncertain.",
    )
    body = st.text_area(
        "Ticket body",
        height=160,
        placeholder="Paste the customer's ticket body here...",
    )
    submitted = st.form_submit_button("Analyze ticket", use_container_width=True)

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

    st.write("")
    html(ui.eyebrow("Result"))

    # Overrides are read before the summary is drawn, so the widgets live in an expander that
    # is rendered further down but declared here.
    options_by_field = {
        "type": (predicted["type"],) + tuple(
            item for item in TYPE_OPTIONS if item != predicted["type"]),
        "queue": (predicted["queue"],) + tuple(
            item for item in QUEUE_OPTIONS if item != predicted["queue"]),
        "priority": (predicted["priority"],) + tuple(
            item for item in PRIORITY_OPTIONS if item != predicted["priority"]),
    }
    decision_slot = st.container()
    with st.expander("Operator override (display only)"):
        st.caption("Overrides change the displayed labels only. They are not saved and do not "
                   "change the pipeline decision.")
        override_cols = st.columns(3)
        selected = {}
        for column, field, label in zip(
                override_cols, ("type", "queue", "priority"), ("Type", "Queue", "Priority")):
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

    with decision_slot:
        if view["status"] == "Auto-Draft Ready":
            st.success("Auto-Draft Ready", icon="✅")
        else:
            st.error("Escalate to On-Call Engineer", icon="🚨")
        html(ui.ticket_heading(view["subject"]))
        col2, col3, col4 = st.columns([1, 1.6, 1])
        col2.metric("Type", view["type"] or "Unavailable")
        col3.metric("Queue", view["queue"] or "Unavailable")
        col4.metric("Priority", view["priority"] or "Unavailable")
        if view["overrides"]:
            st.caption("Display overrides applied: " + ", ".join(
                "%s: %s -> %s" % (field, view["predicted"][field], value)
                for field, value in view["overrides"].items()))

    chosen_language = st.session_state.get("latest_reply_language")
    tab_triage, tab_evidence, tab_draft, tab_latency = st.tabs(
        ["Triage", "Evidence", "Draft reply", "Latency"])

    with tab_triage:
        left, right = st.columns([1, 1], gap="large")
        with left:
            html(ui.eyebrow("Labels"))
            html(ui.label_chips(view))
            html(ui.eyebrow("Model confidence"))
            html(ui.confidence_bars(view["confidence"]))
            language_conf = view["language_confidence"]
            st.caption("Detected language: %s%s" % (
                view["language"] or "unknown",
                " (%.1f%% confidence)" % (language_conf * 100)
                if language_conf is not None else ""))
            if chosen_language:
                st.caption("Reply language selected by operator: %s" % chosen_language)
            elif view["language"] == "unknown":
                st.warning("Language is unclear. Select English or German above and submit "
                           "again. Automatic drafting uses English when detection is uncertain.")
        with right:
            html(ui.eyebrow("Escalation rules"))
            if view["reasons"]:
                html(ui.reasons_html(view["reasons"]))
            else:
                html(ui.chip("No rule fired", "green", dot=True))

    with tab_evidence:
        st.subheader("Retrieved precedents")
        st.caption("Most similar resolved tickets from the knowledge base (kb_train only).")
        if view["precedents"]:
            html("".join(ui.precedent_card(precedent, rank)
                         for rank, precedent in enumerate(view["precedents"], start=1)))
        else:
            st.info("No precedents were retrieved.")

    with tab_draft:
        st.subheader("Generated draft")
        st.caption("Draft, not sent. Review the reply and its cited evidence before using it.")
        if view["draft"]:
            with st.container(border=True):
                st.markdown(cited_draft_markdown(view["draft"], view["cited_ids"]))
            if view["cited_ids"]:
                st.caption("Click a cited ticket ID to jump to its full historical answer.")
                html(ui.eyebrow("Cited ticket resolutions"))
                for ticket_id in view["cited_ids"]:
                    if not isinstance(ticket_id, str) or not re.fullmatch(r"TKT-\d{5}", ticket_id):
                        continue
                    html('<span id="past-answer-%s"></span>' % ticket_id)
                    with st.container(border=True):
                        st.markdown("**%s**" % ticket_id)
                        answer = view["cited_answers"].get(ticket_id)
                        if answer:
                            st.text(answer)
                        else:
                            st.info("No historical answer is available for this ticket in "
                                    "kb_train.")
        elif view["model_down"]:
            # FR-C7: triage, badge and precedents stay valid; only the draft is missing.
            st.warning("No draft available: model unavailable. Write the reply yourself; the "
                       "triage, escalation decision and precedents above are unaffected.")
            for note in view["draft_notes"]:
                st.caption("%s: %s" % (note["code"], note["message"]))
            st.button("Insert ask-for-details template", on_click=insert_ask_details_template,
                      args=(chosen_language or view["language"],))
            st.text_area("Your reply (not sent from here)", key="reply_editor", height=140)
        else:
            st.info(view["draft_note"] or "Draft withheld")

    with tab_latency:
        st.metric("Total latency", "%.1f ms" % view["latency_ms"])
        timing_rows = [
            {"Step": step.replace("_", " ").title(),
             "Time": "%.2f ms" % duration if duration > 0 else "Not run"}
            for step, duration in view["timings_ms"].items()
        ]
        timing_rows.append({"Step": "End to end", "Time": "%.2f ms" % view["latency_ms"]})
        st.table(timing_rows)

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
    share_col.metric("Share escalated", percent(session["share"]))
    rule_col, group_col = st.columns(2, gap="large")
    with rule_col:
        html(ui.eyebrow("Session share by rule"))
        st.table([
            {"Rule": "%s · %s" % (reason, ui.RULE_LABELS.get(reason, "Note")),
             "Share": percent(share)}
            for reason, share in session["share_by_reason"].items()
        ] or [{"Rule": "No escalations", "Share": "0.0%"}])
    with group_col:
        html(ui.eyebrow("Escalated tickets by reason and queue"))
        if session["groups"]:
            st.table([
                {"Reason": row["reason"], "Queue": row["queue"], "Tickets": row["count"]}
                for row in session["groups"]
            ])
        else:
            st.info("No escalated tickets in this session.")
else:
    st.info("Submit tickets to build session escalation metrics.")

html(ui.eyebrow("Holdout evaluation share"))
holdout = load_holdout_escalation_summary()
if holdout is None:
    st.info("No usable scored holdout report found (missing, invalid, or generated with stubs). "
            "Run `python3 -m eval.run_e2e predict` and then "
            "`python3 -m eval.run_e2e score` to make holdout shares available.")
else:
    total_col, true_col = st.columns(2)
    total_col.metric("Predicted holdout escalation share",
                     "%s (%d tickets)" % (percent(holdout["share"]), holdout["n_tickets"]))
    true_col.metric("True-label GR1 share", percent(holdout["true_gr1_share"]))
    st.table([
        {"Rule": reason, "Share": percent(share)}
        for reason, share in holdout["share_by_reason"].items()
    ] or [{"Rule": "No escalations", "Share": "0.0%"}])
