"""Reliability assessment and operational heuristic recommendation component."""

from __future__ import annotations

from typing import Any

import streamlit as st


def render_reliability_warning(explanation: dict[str, Any]) -> None:
    """Show reliability reasons up front only when the forecast is not normal."""
    rel = explanation.get("reliability", {})
    status = str(rel.get("status", "Unknown"))
    if "normal" in status.lower():
        return
    reasons = " ".join(str(r) for r in rel.get("reasons", []) or [])
    st.warning(f"**{status}.** {reasons}")
