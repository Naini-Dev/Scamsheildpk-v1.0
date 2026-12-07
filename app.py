import json
from pathlib import Path

import pandas as pd
import streamlit as st

from detector.explanations import (
    build_text_report,
    generate_explanation,
    get_recommendations,
    highlight_message_html,
)
from detector.rules import analyze_message
from utils.history import clear_history, get_history, save_history


TEST_MESSAGES_FILE = Path(__file__).resolve().parent / "data" / "test_messages.json"
LOW_RISK = "Low"
MEDIUM_RISK = "Medium"
HIGH_RISK = "High"
OWN_MESSAGE_OPTION = "-- Type your own message --"
RISK_COLORS = {
    LOW_RISK: "#2e7d32",
    MEDIUM_RISK: "#ed6c02",
    HIGH_RISK: "#d32f2f",
}
RISK_BACKGROUNDS = {
    LOW_RISK: "#e8f5e9",
    MEDIUM_RISK: "#fff3e0",
    HIGH_RISK: "#ffebee",
}


def load_sample_messages() -> list[dict]:
    if not TEST_MESSAGES_FILE.exists():
        return []
    try:
        with open(TEST_MESSAGES_FILE, "r", encoding="utf-8") as file:
            samples = json.load(file)
    except (json.JSONDecodeError, OSError):
        return []
    return samples if isinstance(samples, list) else []


def render_risk_meter(score: int, risk: str) -> None:
    color = RISK_COLORS[risk]
    background = RISK_BACKGROUNDS[risk]

    st.markdown(
        f"""
        <div style="background:{background};border-left:6px solid {color};padding:14px 18px;border-radius:8px;margin-bottom:12px;">
            <div style="font-size:14px;color:#444;font-weight:600;">RISK METER</div>
            <div style="font-size:26px;font-weight:700;color:{color};">{risk} Risk — {score}/100</div>
            <div style="width:100%;background:#ddd;height:12px;border-radius:6px;margin-top:8px;overflow:hidden;">
                <div style="width:{score}%;background:{color};height:100%;"></div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


st.set_page_config(
    page_title="ScamShield PK",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ ScamShield PK")
st.caption("Multilingual, Explainable Rule-Based Scam Detection & Awareness System")

st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choose a section",
    ["Message Analyzer", "Analysis History", "About"],
)

if page == "Message Analyzer":
    st.subheader("Analyze a suspicious message")

    col_meta1, col_meta2, col_meta3 = st.columns(3)
    with col_meta1:
        msg_format = st.selectbox(
            "Message format",
            ["SMS", "WhatsApp", "Email", "Other"],
        )
    with col_meta2:
        language = st.selectbox(
            "Message language (note: all 3 rule sets are scanned)",
            ["Auto-Scan All (EN / Roman Urdu / Urdu)", "English", "Roman Urdu", "Urdu", "Mixed"],
        )
    with col_meta3:
        samples = load_sample_messages()
        sample_labels = [OWN_MESSAGE_OPTION] + [
            f"[{s['language']} | {s['expected_class'].title()}] {s['message'][:45]}..."
            for s in samples
        ]
        selected_sample = st.selectbox("Load sample message (optional)", sample_labels)

    default_text = ""
    if selected_sample != OWN_MESSAGE_OPTION:
        idx = sample_labels.index(selected_sample) - 1
        default_text = samples[idx]["message"]

    message = st.text_area(
        "Paste your message here",
        value=default_text,
        height=160,
        placeholder="Enter your SMS, WhatsApp message, or email in English, Roman Urdu, or Urdu...",
    )

    if st.button("🔍 Analyze Message", type="primary"):
        if not message.strip():
            st.warning("Please enter a message first.")
        else:
            result = analyze_message(message)
            save_history(message, result, language=language, msg_format=msg_format)

            st.divider()
            st.subheader("Analysis Results")

            render_risk_meter(result["score"], result["risk"])

            if result["risk"] == "High":
                st.error("⚠️ High Risk: Multiple strong scam indicators detected.")
            elif result["risk"] == "Medium":
                st.warning("⚠️ Medium Risk: Warning signs found — verify independently.")
            else:
                st.success(
                    "Low Risk: No major scam patterns detected. "
                    "This does not guarantee the message is safe."
                )

            st.subheader("Flagged Phrases in Message")
            highlighted_html = highlight_message_html(message, result)
            st.markdown(
                f"<div style='padding:14px;border:1px solid #ddd;border-radius:8px;background:#fafafa;line-height:1.7;font-size:16px;'>{highlighted_html}</div>",
                unsafe_allow_html=True,
            )

            col_res1, col_res2 = st.columns(2)
            with col_res1:
                st.subheader("Why was this result generated?")
                for explanation in generate_explanation(result):
                    st.write("•", explanation)

            with col_res2:
                st.subheader("Recommended Safety Actions")
                for recommendation in get_recommendations(result):
                    st.write("✅", recommendation)

            if result["urls"] or result["phone_numbers"]:
                st.subheader("Extracted Contact & Link Indicators")
                for url in result["urls"]:
                    st.code(f"URL: {url}")
                for phone in result["phone_numbers"]:
                    st.code(f"Phone: {phone}")

            with st.expander("View detailed rule breakdown"):
                if result["findings"]:
                    for finding in result["findings"]:
                        st.write(
                            f"**{finding['category'].replace('_', ' ').title()}** "
                            f"(+{finding['weight']} pts)"
                        )
                        st.write(finding["description"])
                        st.write("Matched: " + ", ".join(finding["matched_patterns"]))
                        st.divider()
                else:
                    st.write("No rules were triggered.")

            report_text = build_text_report(message, language, msg_format, result)
            st.download_button(
                label="📄 Download Analysis Report (.txt)",
                data=report_text,
                file_name="scamshield_report.txt",
                mime="text/plain",
            )

            st.caption(
                "ScamShield PK provides transparent rule-based warnings, "
                "not definitive fraud verification."
            )

elif page == "Analysis History":
    st.subheader("Previous Message Analyses")
    history = get_history()

    if history:
        df = pd.DataFrame(history)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total Analyses", len(df))
        c2.metric("High Risk", int((df["risk"] == "High").sum()))
        c3.metric("Medium Risk", int((df["risk"] == "Medium").sum()))
        c4.metric("Low Risk", int((df["risk"] == "Low").sum()))

        display_cols = [c for c in ["date", "format", "language", "risk", "score", "message"] if c in df.columns]
        st.dataframe(df[display_cols], width="stretch", hide_index=True)

        if st.button("🗑️ Clear History"):
            clear_history()
            st.rerun()
    else:
        st.info("No analysis history available yet.")

elif page == "About":
    st.subheader("About ScamShield PK")
    st.write(
        """
        **ScamShield PK** is a multilingual, explainable rule-based scam awareness
        system designed for Pakistani users.

        It scans SMS, WhatsApp messages, and emails across:
        - **English**
        - **Roman Urdu** (with spelling variation normalization)
        - **Urdu** (with diacritic and character variant normalization)

        It detects:
        - Requests for sensitive data (OTP, PIN, passwords)
        - Account blocking / suspension threats
        - Fake financial prizes and lottery claims
        - Artificial urgency and pressure tactics
        - Suspicious URLs, raw IP links, phone numbers, and excessive caps/punctuation
        """
    )
    st.warning("Privacy notice: Analysis history is saved locally in history.json. Never enter real OTPs or banking credentials.")