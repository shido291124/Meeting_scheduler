from __future__ import annotations

import json
from dataclasses import dataclass

import requests
import streamlit as st


@dataclass(frozen=True)
class ApiConfig:
    base_url: str


def api(cfg: ApiConfig, method: str, path: str, json_body=None):
    url = cfg.base_url.rstrip("/") + path
    r = requests.request(method=method, url=url, json=json_body, timeout=15)
    if r.status_code >= 400:
        raise RuntimeError(f"{r.status_code} {r.text}")
    return r.json()


st.set_page_config(page_title="Negotiator AI", layout="wide")
st.title("Negotiator AI — Smart Meeting Scheduler (MVP)")

cfg = ApiConfig(base_url=st.sidebar.text_input("API Base URL", value="http://127.0.0.1:8000"))

col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("My Availability")
    username = st.text_input("Username", value="user_a")
    busy_text = st.text_area(
        "Busy times (one per line)",
        height=160,
        placeholder="Tue 09:00-11:00\n2026-02-02 13:00-15:00",
    )
    pref_text = st.text_area(
        "Preferences (free text)",
        height=120,
        placeholder="I hate Mondays\nNo mornings\nPrefer after 4pm",
    )
    if st.button("Save my profile", type="primary"):
        payload = {
            "username": username,
            "timezone": "local",
            "busy_text": busy_text,
            "preferences_text": pref_text,
        }
        out = api(cfg, "POST", "/profile", json_body=payload)
        st.success(f"Saved profile for {out['username']}.")

    st.divider()
    st.subheader("Known users")
    if st.button("Refresh user list"):
        try:
            out = api(cfg, "GET", "/users")
            st.session_state["users"] = out["users"]
        except Exception as e:
            st.error(str(e))
    st.write(st.session_state.get("users", []))

with col2:
    st.subheader("Book a Meeting")
    user_a = st.text_input("User A", value="user_a")
    user_b = st.text_input("User B", value="user_b")

    horizon_days = st.slider("Search horizon (days)", min_value=1, max_value=30, value=7)
    slot_minutes = st.select_slider("Slot length (minutes)", options=[15, 30, 45, 60], value=30)
    workday = st.slider("Working hours", min_value=0, max_value=24, value=(9, 17))

    if st.button("Schedule with User B"):
        payload = {
            "user_a": user_a,
            "user_b": user_b,
            "horizon_days": int(horizon_days),
            "slot_minutes": int(slot_minutes),
            "workday_start_hour": int(workday[0]),
            "workday_end_hour": int(workday[1]),
        }
        try:
            out = api(cfg, "POST", "/schedule", json_body=payload)
        except Exception as e:
            st.error(str(e))
            st.stop()

        st.subheader("AI / Agent Status")
        thinking = out.get("thinking", [])
        st.text_area("Thinking log", value="\n".join(thinking), height=180)

        st.subheader("Decision")
        st.write({"kind": out.get("kind"), "start": out.get("start"), "end": out.get("end")})
        st.write(out.get("explanation", ""))

        st.subheader("Message to users")
        st.text_area("Negotiation message", value=out.get("message_to_users", ""), height=120)

        with st.expander("Raw response"):
            st.code(json.dumps(out, indent=2), language="json")

