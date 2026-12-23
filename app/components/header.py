"""Daily Planning heading and day/model controls."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from app.data_loader import AppMetadata, MODEL_DISPLAY_NAMES, MODEL_ORDER, get_split_for_date
from app.theme import keep_choice, reliability_badge_colors, render_status, store_choice


def _day_type(profile: dict[str, Any]) -> str:
    if int(profile.get("is_holiday", 0)) == 1:
        return "Holiday"
    if int(profile.get("is_weekend", 0)) == 1:
        return "Weekend"
    return "Working day"


def _step_day(dates: list[str], step: int) -> None:
    position = dates.index(st.session_state["day"]) + step
    st.session_state["day"] = dates[min(max(position, 0), len(dates) - 1)]


def render_day_heading(date_str: str, meta: AppMetadata, explanation: dict[str, Any]) -> None:
    """Render the chosen day as the page heading, with day type and reliability."""
    period = "test period" if get_split_for_date(date_str, meta) == "test" else "validation period"
    status = str(explanation.get("reliability", {}).get("status", "Unknown"))
    color, _ = reliability_badge_colors(status)
    day = pd.Timestamp(date_str)
    st.markdown(
        f'<h1 class="bsd-h1">{day.strftime("%A")} {day.day} {day.strftime("%B %Y")}</h1>'
        f'<p class="bsd-lead">{_day_type(explanation.get("calendar_profile", {}))}, {period}. '
        f"{render_status(status, color)}</p>",
        unsafe_allow_html=True,
    )


def render_day_controls(meta: AppMetadata) -> tuple[str, str]:
    """Render day and model controls; return (selected_date, selected_model)."""
    dates = meta.available_dates
    keep_choice("day", meta.default_date)
    keep_choice("model", MODEL_ORDER[0])

    col_date, col_step, col_model = st.columns([1.2, 1.3, 1.2], gap="small", vertical_alignment="bottom")
    with col_date:
        selected_date = st.selectbox(
            "Day", options=dates, key="day", format_func=lambda d: pd.Timestamp(d).strftime("%a %d %b %Y")
        )
    with col_step, st.container(horizontal=True, gap="small"):
        st.button("Previous day", on_click=_step_day, args=(dates, -1), disabled=selected_date == dates[0])
        st.button("Next day", on_click=_step_day, args=(dates, 1), disabled=selected_date == dates[-1])
    with col_model:
        selected_model = st.selectbox(
            "Forecast model", options=MODEL_ORDER, key="model", format_func=lambda m: MODEL_DISPLAY_NAMES.get(m, m)
        )
    store_choice("day")
    store_choice("model")
    return str(selected_date), str(selected_model)
