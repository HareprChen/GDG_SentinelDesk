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

        st.subheader(view["status"])
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Subject", view["subject"])
        col2.metric("Type", view["type"] or "Unavailable")
        col3.metric("Queue", view["queue"] or "Unavailable")
        col4.metric("Priority", view["priority"] or "Unavailable")

        st.caption("Language: %s" % (view["language"] or "unknown"))

        if view["reasons"]:
            st.markdown("**Escalation reasons**")
            for reason in view["reasons"]:
                st.write("- " + reason)

        st.subheader("Generated draft")
        if view["draft"]:
            st.write(view["draft"])
        else:
            st.info(view["draft_note"] or "Draft withheld")

        st.caption(view["caveat"])
