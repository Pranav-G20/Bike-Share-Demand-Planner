"""Schedule of bike moves for the top three predicted peak hours."""

from __future__ import annotations

import re
from typing import Any

import streamlit as st

from app.theme import render_section


def _clean_peak_text(op_text: str, warning: str | None) -> str:
    """Avoid duplicating the uncertainty warning when it is rendered separately."""
    if not warning:
        return op_text
    cleaned = re.sub(r"\s*Caution\s*\([^)]*\):\s*", " ", op_text).replace(warning, "").strip()
    return cleaned


def _move_window(hour: int) -> str:
    """Rule of thumb: rebalance 1-2 hours before a predicted peak."""
    if hour < 2:
        return "Before the day starts"
    return f"{hour - 2:02d}:00 to {hour - 1:02d}:00"


def render_peaks_section(explanation: dict[str, Any]) -> None:
    """Render the schedule: when to move bikes for the three busiest hours."""
    peaks = explanation.get("top_three_peaks", [])
    if not peaks:
        render_section("When to move bikes")
        st.info("No forecast peak hours are available for this day.")
        return

    rows: list[str] = []
    # Reasons already shown in the reliability warning are not repeated here
    shown = " ".join(str(r) for r in explanation.get("reliability", {}).get("reasons", []) or [])
    warnings: list[str] = []
    for peak in sorted(peaks, key=lambda p: int(p.get("hour", 0))):
        hour = int(peak.get("hour", 0))
        pred = peak.get("predicted_rentals")
        ref = peak.get("comparable_hour_reference")
        diff = peak.get("difference_vs_comparable")
        warn = peak.get("uncertainty_warning")
        if warn and str(warn) not in warnings and str(warn) not in shown:
            warnings.append(str(warn))
        expected = f"{pred:,.0f} rentals" if pred is not None else "no forecast"
        lead = "Busiest hour" if int(peak.get("rank", 0)) == 1 else "Peak"
        if diff is None or ref is None:
            compare = "No typical day to compare"
        else:
            compare = f"{abs(diff):,.0f} {'more' if diff >= 0 else 'fewer'} than a typical {ref:,.0f}"
        rows.append(
            f'<div class="bsd-move"><i></i><div><div class="bsd-window">{_move_window(hour)}</div>'
            f'<div class="bsd-for">{lead} at {hour:02d}:00, <span class="bsd-num">{expected}</span></div>'
            f'<div class="bsd-sub">{compare}</div></div></div>'
        )
    st.markdown(
        f'<div class="bsd-plan"><h2 class="bsd-section-title">When to move bikes</h2><div class="bsd-sub">Expected rentals are for the peak hour.</div>{"".join(rows)}'
        f'<div class="bsd-sub" style="margin-top:20px;">A rule of thumb: one to two hours before each peak. '
        f"The model does not choose these times.</div></div>",
        unsafe_allow_html=True,
    )
    if warnings:
        st.warning(" ".join(warnings))
