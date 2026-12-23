"""Layered forecast explanation: plain-language summary -> drivers -> chart -> technical audit."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.theme import COLORS, chart_layout, render_section

MODEL_DRIVER_CONTEXT: dict[str, tuple[str, str]] = {
    "lightgbm": (
        "Influential Model Factors (Native TreeSHAP Contributions)",
        "Contributions sum across the 24 hours to the raw LightGBM prediction relative to the training baseline.",
    ),
    "seasonal_naive": (
        "Influential Reference Factors (7-Day Lagged Observations)",
        "Seasonal Naive repeats observed ridership from 168 hours (7 days) earlier; no learned feature weights are used.",
    ),
    "holt_winters": (
        "Influential State-Space Components (Level, Trend & Weekly Seasonal)",
        "Additive Holt-Winters decomposes the forecast into filtered level, trend, and 168-hour seasonal state components.",
    ),
}


def _wrap_label(label: str, max_len: int = 30) -> str:
    if len(label) <= max_len:
        return label
    words = label.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_len:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return "<br>".join(lines)


def render_explanation_section(
    hourly_df: pd.DataFrame,
    explanation: dict[str, Any],
) -> None:
    """Render one short reason and one chart; keep the full detail in an expander."""
    daily = explanation.get("daily_explanation", {})
    model_id = str(explanation.get("model_identifier", "lightgbm"))
    main_factors = daily.get("main_factors", []) or []
    factor_title, factor_caption = MODEL_DRIVER_CONTEXT.get(
        model_id,
        ("Influential Model Factors", "Model-grounded factor decomposition from the explanation artifact."),
    )

    reason = factor_caption
    if model_id == "lightgbm" and main_factors:
        effects = [(str(f.get("display_label", "")), float(f.get("effect_value", 0.0))) for f in main_factors]
        parts = []
        up = max(effects, key=lambda e: e[1])
        down = min(effects, key=lambda e: e[1])
        if up[1] > 0:
            parts.append(f"{up[0].capitalize()} raised it most, by {up[1]:,.0f} rentals.")
        if down[1] < 0:
            parts.append(f"{down[0].capitalize()} lowered it most, by {abs(down[1]):,.0f} rentals.")
        reason = " ".join(parts) + " Bars show rentals added or removed from the model's own starting level, not from a typical day."
    render_section("Why this forecast", reason)

    if main_factors:
        rev_factors = list(reversed(main_factors))
        full_labels = [str(f.get("display_label", f.get("internal_key", ""))) for f in rev_factors]
        short_labels = [_wrap_label(lbl, 30) for lbl in full_labels]
        vals = [float(f.get("effect_value", 0.0)) for f in rev_factors]
        bar_colors = [COLORS["teal"] if v >= 0 else COLORS["slate"] for v in vals]

        min_v = min(vals + [0.0])
        max_v = max(vals + [0.0])
        span = max(max_v - min_v, 1.0)
        x_min = min_v - (0.28 * span if min_v < 0 else 0.06 * span)
        x_max = max_v + (0.24 * span if max_v > 0 else 0.06 * span)

        fig = go.Figure(
            go.Bar(
                x=vals,
                y=short_labels,
                orientation="h",
                marker_color=bar_colors,
                text=[f"{v:+,.0f}" for v in vals],
                textposition="outside",
                textfont=dict(size=15, color=COLORS["ink"]),
                cliponaxis=False,
                customdata=full_labels,
                hovertemplate="<b>%{customdata}</b><br>Contribution: %{x:+,.1f} rentals<extra></extra>",
            )
        )
        fig.update_layout(
            **chart_layout(
                height=max(200, 50 * len(vals) + 20),
                margin=dict(l=4, r=8, t=6, b=4),
                bargap=0.42,
                xaxis=dict(
                    range=[x_min, x_max], showgrid=False, showticklabels=False,
                    zeroline=True, zerolinecolor=COLORS["border_strong"],
                ),
                yaxis=dict(automargin=True, tickfont=dict(size=14, color=COLORS["ink"])),
            )
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.caption("No factor decomposition available for this model/date.")


def render_detail_section(hourly_df: pd.DataFrame, explanation: dict[str, Any]) -> None:
    """Keep the full explanation, hourly table and checks available on demand."""
    daily = explanation.get("daily_explanation", {})
    factor_title, factor_caption = MODEL_DRIVER_CONTEXT.get(
        str(explanation.get("model_identifier", "lightgbm")),
        ("Influential Model Factors", "Model-grounded factor decomposition from the explanation artifact."),
    )
    with st.expander("Full explanation, hourly table and checks"):
        st.markdown(str(daily.get("operator_summary", "No explanation summary available.")))
        st.markdown(str(daily.get("operator_recommendation", "")))
        for peak in explanation.get("top_three_peaks", []):
            st.markdown(str(peak.get("operator_explanation", "")))
        st.caption(f"{factor_title}. {factor_caption}")

        rel = explanation.get("reliability", {})
        st.markdown(f"**Reliability: {rel.get('status', 'Unknown')}**")
        for reason_text in rel.get("reasons", []) or []:
            st.markdown(f"- {reason_text}")
        st.caption("Rule-based check on data completeness and similar-day count; not a prediction interval.")
        source = explanation.get("_artifact_source", "precomputed")
        st.caption(f"Model version: {explanation.get('model_version', 'N/A')} | Explanation: {source}")

        table_df = pd.DataFrame(
            {
                "Hour": hourly_df["hour_label"],
                "Display Prediction": hourly_df["display_prediction"].map(
                    lambda v: "Unavailable" if pd.isna(v) else f"{v:,.1f}"
                ),
                "Raw Prediction": hourly_df["raw_prediction"].map(
                    lambda v: "Unavailable" if pd.isna(v) else f"{v:,.2f}"
                ),
                "Status": hourly_df["display_status"],
                "Observed Actual": hourly_df["actual"].map(
                    lambda v: "Missing" if pd.isna(v) else f"{v:,.0f}"
                ),
                "Comparable Mean": hourly_df["comparable_mean"].map(
                    lambda v: "Unavailable" if pd.isna(v) else f"{v:,.1f}"
                ),
            }
        )
        st.dataframe(table_df, use_container_width=True, hide_index=True)

        recon = explanation.get("reconciliation", {})
        limitations = explanation.get("model_limitations", []) or []
        recon_text = (
            f"Reconciliation method: {recon.get('method', 'N/A')} | "
            f"Reconciled against raw prediction: {recon.get('reconciled', 'N/A')} | "
            f"Max abs diff: {recon.get('max_abs_difference', 'N/A')}"
        )
        st.caption(recon_text)
        for lim in limitations:
            st.caption(f"Model note: {lim}")
