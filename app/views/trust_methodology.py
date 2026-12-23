"""Trust & Methodology page: what the forecast uses, how it was checked, and its limits."""

from __future__ import annotations

import html
from typing import Any

import pandas as pd
import streamlit as st

from app.data_loader import load_selection_report, load_trust_artifacts
from app.theme import COLORS, render_facts, render_page_title, render_section
from src.explainability.model_adapters import FEATURE_DISPLAY_MAP

CALENDAR_FEATURES = {
    "hour", "day_of_week", "day_of_month", "month",
    "is_weekend", "is_holiday", "is_workingday", "season",
}


def _render_input_experiments(experiments: list[dict[str, Any]]) -> None:
    """Show each changed input beside its effect on the forecast and on the explanation."""
    moves = [
        (float(e["pred_delta"]), float(e["pert_shap"]) - float(e["orig_shap"])) for e in experiments
    ]
    same = sum(1 for forecast, effect in moves if forecast * effect > 0)
    opposite = sum(1 for forecast, effect in moves if forecast * effect < 0)
    st.markdown(
        f"One input was changed at a time and LightGBM was run again. The forecast and the input's stated effect moved "
        f"the same way in {same} of {len(moves)} tests, and opposite ways in {opposite}. "
        "Inputs interact, so an effect describes the model and does not prove a cause."
    )
    rows = "".join(
        f"<tr><td>{pd.Timestamp(e['date']).strftime('%d %b')}, {int(e['hour']):02d}:00</td>"
        f"<td>{html.escape(FEATURE_DISPLAY_MAP.get(e['feature'], e['feature']))}</td>"
        f"<td>{float(e['orig_val']):,.0f} to {float(e['pert_val']):,.0f}</td>"
        f"<td>{float(e['orig_raw_pred']):,.0f} to {float(e['pert_raw_pred']):,.0f}</td>"
        f"<td>{float(e['orig_shap']):+,.0f} to {float(e['pert_shap']):+,.0f}</td></tr>"
        for e in experiments
    )
    st.markdown(
        '<div class="bsd-table"><table><thead><tr><th>Forecast hour</th><th>Input changed</th><th>Input value</th>'
        f"<th>Forecast rentals</th><th>Stated effect</th></tr></thead><tbody>{rows}</tbody></table></div>",
        unsafe_allow_html=True,
    )
    st.caption("Forecasts are before negative values are set to zero. For yes/no inputs, 1 means yes and 0 means no.")


def render_trust_methodology_page() -> None:
    """Render the Trust & Methodology page from saved audit and config artifacts."""
    trust = load_trust_artifacts()
    features = load_selection_report().get("feature_list", [])
    acceptance = trust["acceptance"]
    registry = trust["frozen_registry"]
    n_verified = sum(1 for r in registry if r.get("Status") == "Verified")
    audit = trust["task9_audit"].get("lightgbm_native_contribution_audit", {})

    render_page_title(
        "Trust and methodology",
        "Each forecast is made at midnight, using only what was known by then.",
    )
    if n_verified < len(registry):
        st.error(f"{len(registry) - n_verified} saved files are missing or have changed. See the file list below.")

    render_section("Which dates did what", "The periods run in order, so the models never train on later dates.")
    periods = [
        ("Training", 675, COLORS["border_strong"], "1 January 2011 to 5 November 2012"),
        ("Validation", 28, COLORS["blue"], "6 November to 3 December 2012. Used to choose the model."),
        ("Final test", 28, COLORS["teal"], "4 to 31 December 2012. Used to report the result."),
    ]
    segments = "".join(f'<i style="flex:{days};background:{color};"></i>' for _, days, color, _ in periods)
    labels = "".join(
        f'<div><b style="--swatch:{color};">{name}, {days} days</b><br>{text}</div>' for name, days, color, text in periods
    )
    st.markdown(
        f'<div class="bsd-timeline" aria-hidden="true">{segments}</div><div class="bsd-periods">{labels}</div>',
        unsafe_allow_html=True,
    )

    col_left, col_right = st.columns(2, gap="large")
    with col_left:
        render_section("What the forecast uses")
        render_facts(
            [
                ("Uses", "The calendar, and past rentals from at least 24 hours before the hour being forecast."),
                ("Leaves out weather", "The data has observed weather only. A real midnight forecast would not have it."),
                ("Leaves out rider type", "Casual and registered counts are only known after the day is over."),
                ("Missing hours", "They stay missing and show as gaps. They are never counted as zero."),
            ]
        )
    with col_right:
        render_section("What was checked")
        max_gap = float(audit.get("max_reconciliation_error_all_56", float("nan")))
        gap_text = "less than 0.001" if max_gap < 0.001 else f"{max_gap:.3f}"
        render_facts(
            [
                ("Saved files", f"{n_verified} of {len(registry)} match their recorded fingerprints. Checked when this app loaded them."),
                (
                    "Explanations",
                    f"LightGBM's factors add up to its forecast on all 56 days. The largest gap was {gap_text} rentals.",
                ),
                (
                    "Changed inputs",
                    f"{int(audit.get('perturbation_experiments_count', 0))} experiments changed an input and compared the explanation with the new forecast.",
                ),
            ]
        )

    col_left, col_right = st.columns(2, gap="large")
    with col_left:
        render_section("How each model explains a forecast")
        render_facts(
            [
                ("LightGBM", f"Splits the forecast across its {len(features)} inputs, so each one has an effect in rentals."),
                ("Holt-Winters", "Splits the forecast into a base level, a trend and a weekly pattern."),
                ("Seasonal Naive", "Repeats the same hour from a week earlier. If that hour is missing, there is no forecast."),
            ]
        )
    with col_right:
        render_section("Known limits")
        render_facts(
            [
                ("Weather swings", "A sudden change in weather can move demand in ways these forecasts will miss."),
                ("Reliability", "The label comes from rules about data gaps and similar days. It is not a probability."),
                ("Negative forecasts", "LightGBM and Holt-Winters can go below zero overnight. Those hours show as zero."),
                ("Holt-Winters", "Its fitting stopped at the iteration limit before it fully settled."),
            ]
        )

    st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
    experiments = audit.get("perturbation_experiments", [])
    with st.expander(f"What happened when {len(experiments)} inputs were changed"):
        _render_input_experiments(experiments)

    with st.expander("Audit findings"):
        st.caption(f"Recorded audit result: {acceptance.get('overall_status', 'Unknown')}")
        for item in acceptance.get("warnings_disposition", {}).values():
            st.markdown(f"**{item.get('title', '')}**")
            st.markdown(f"{item.get('classification', '')}. {item.get('disposition', '').capitalize()}.")
            st.text(str(item.get("details", "")))

    with st.expander(f"The {len(features)} model inputs"):
        st.dataframe(
            pd.DataFrame(
                {
                    "Input": [FEATURE_DISPLAY_MAP.get(f, f) for f in features],
                    "Type": ["Calendar" if f in CALENDAR_FEATURES else "Past rentals" for f in features],
                    "Column name": features,
                }
            ),
            use_container_width=True,
            hide_index=True,
        )

    with st.expander(f"The {len(registry)} saved files and their fingerprints"):
        st.caption("SHA-256 values compared with docs/PACKAGING_VERIFICATION.md.")
        st.dataframe(pd.DataFrame(registry), use_container_width=True, hide_index=True)
