"""Daily Planning page composition."""

from __future__ import annotations

import streamlit as st

from app.components.charts import render_hourly_demand_chart
from app.components.explanations import render_detail_section, render_explanation_section
from app.components.header import render_day_controls, render_day_heading
from app.components.peaks import render_peaks_section
from app.components.reliability import render_reliability_warning
from app.components.summary import render_summary_strip
from app.data_loader import (
    AppMetadata,
    build_hourly_view,
    load_explanation_day,
    load_forecast_day,
)


def render_daily_planning_page(meta: AppMetadata) -> None:
    """Render the complete Daily Planning operational view."""
    heading = st.container()
    selected_date, selected_model = render_day_controls(meta)

    with st.spinner("Loading the forecast"):
        forecast_df = load_forecast_day(selected_model, selected_date)
        explanation = load_explanation_day(selected_model, selected_date)
        hourly_df = build_hourly_view(forecast_df, explanation)

    with heading:
        render_day_heading(selected_date, meta, explanation)
    render_reliability_warning(explanation)

    col_plan, col_chart = st.columns([1, 2.35], gap="large")
    with col_plan:
        render_peaks_section(explanation)
    with col_chart:
        render_hourly_demand_chart(hourly_df, explanation)

    col_day, col_why = st.columns([1, 1.35], gap="large")
    with col_day:
        render_summary_strip(hourly_df, explanation)
    with col_why:
        render_explanation_section(hourly_df, explanation)
    render_detail_section(hourly_df, explanation)
