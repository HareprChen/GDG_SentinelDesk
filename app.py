"""Streamlit console skeleton for SentinelDesk."""

import streamlit as st

from src.console import ticket_summary
from src.pipeline import run


st.set_page_config(page_title="SentinelDesk", page_icon="SD", layout="wide")
st.title("SentinelDesk")
st.caption("Paste an incoming support ticket to run triage and the escalation gate.")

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
            view = ticket_summary(run(subject or None, body))

        if view["status"] == "Auto-Draft Ready":
            st.success("Auto-Draft Ready")
        else:
            st.error("Escalate to On-Call Engineer")

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Subject", view["subject"])
        col2.metric("Type", view["type"] or "Unavailable")
        col3.metric("Queue", view["queue"] or "Unavailable")
        col4.metric("Priority", view["priority"] or "Unavailable")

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
