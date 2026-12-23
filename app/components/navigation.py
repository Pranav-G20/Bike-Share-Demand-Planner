"""Top bar with the product name and page navigation."""

from __future__ import annotations

import html

import streamlit as st

NAV_ITEMS = [
    "Daily Planning",
    "Model Performance",
    "Trust & Methodology",
]


def render_top_bar() -> str:
    """Render the top bar and return the active page name."""
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        st.markdown('<div class="bsd-brand">Bike-Share Demand Planner</div>', unsafe_allow_html=True, width="content")
        page = st.radio(
            "Page", options=NAV_ITEMS, index=0, horizontal=True, label_visibility="collapsed", width="content"
        )
    return str(page)


def render_scope_note(selected_model_label: str) -> None:
    """State what data the app shows."""
    st.markdown(
        f'<p class="bsd-sub" style="margin-top:28px;">Saved forecasts for 6 November to 31 December 2012. '
        f"Recommended model: {html.escape(selected_model_label)}.</p>",
        unsafe_allow_html=True,
    )
