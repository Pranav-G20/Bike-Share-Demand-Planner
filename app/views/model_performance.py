"""Model Performance page: how far off each model was, day by day, and why one was chosen."""

from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.data_loader import (
    MODEL_DISPLAY_NAMES,
    MODEL_ORDER,
    load_selection_report,
    load_split_comparison,
    load_split_daily_errors,
    load_tuning_tables,
)
from app.theme import (
    COLORS,
    MODEL_COLORS,
    chart_layout,
    keep_choice,
    render_bars,
    render_facts,
    render_page_title,
    render_section,
    store_choice,
)

def _row(df: pd.DataFrame, model: str) -> pd.Series:
    return df.loc[df["model"] == model].iloc[0]


def render_model_performance_page() -> None:
    """Render the Model Performance page from saved selection and metric artifacts."""
    test = load_split_comparison("test")
    val = load_split_comparison("validation")
    lgb_mae = float(_row(test, "lightgbm")["common_mae"])
    naive_mae = float(_row(test, "seasonal_naive")["common_mae"])
    render_page_title(
        "Model performance",
        f"In the final test, LightGBM was off by about {lgb_mae:.0f} rentals an hour on average. "
        f"Repeating last week was off by {naive_mae:.0f}.",
    )

    keep_choice("period", "test")
    keep_choice("basis", "common")
    col_split, col_basis = st.columns(2, gap="medium")
    with col_split:
        split = st.selectbox(
            "Period",
            options=["test", "validation"],
            key="period",
            format_func=lambda s: (
                "Final test, 4 to 31 Dec 2012" if s == "test" else "Validation, 6 Nov to 3 Dec 2012"
            ),
        )
    with col_basis:
        basis = st.selectbox(
            "Hours scored",
            options=["common", "full"],
            key="basis",
            format_func=lambda b: (
                "Same hours for every model" if b == "common" else "Every hour each model could forecast"
            ),
        )
    store_choice("period")
    store_choice("basis")

    comp_df = test if split == "test" else val
    prefix = "common_" if basis == "common" else ""
    mae_col, rmse_col, peak_col = f"{prefix}mae", f"{prefix}rmse", f"{prefix}peak_hour_mae"
    best_peak = str(comp_df.loc[comp_df[peak_col].idxmin(), "model"])

    col_scores, col_why = st.columns([1.25, 1], gap="large")
    with col_scores:
        render_section(
            "Average error, rentals per hour",
            f"Shorter is better. {MODEL_DISPLAY_NAMES.get(best_peak, best_peak)} did best in the busiest hours. "
            "RMSE counts large misses more heavily.",
        )
        render_bars(
            [
                (
                    MODEL_DISPLAY_NAMES.get(str(row["model"]), str(row["model"])),
                    float(row[mae_col]),
                    f"{float(row[mae_col]):.1f}",
                    MODEL_COLORS.get(str(row["model"]), COLORS["ink"]),
                    f"{float(row[peak_col]):.1f} in the busiest hours. RMSE {float(row[rmse_col]):.1f}",
                )
                for _, row in comp_df.sort_values(mae_col).iterrows()
            ]
        )

    v_lgb, v_hw, v_sn = (_row(val, m) for m in MODEL_ORDER)
    v_peak_gap = float(v_lgb["common_peak_hour_mae"]) - float(v_hw["common_peak_hour_mae"])
    peak_text = (
        f"Holt-Winters was closer in the busiest hours, by {v_peak_gap:.1f} rentals an hour."
        if v_peak_gap > 0
        else f"It was also closer than Holt-Winters in the busiest hours, by {abs(v_peak_gap):.1f} rentals an hour."
    )
    with col_why:
        render_section("Why LightGBM was chosen", "Decided on the validation period, before the final test was scored.")
        render_facts(
            [
                (
                    "Lowest average error",
                    f"{float(v_lgb['common_mae']):.1f} rentals an hour, against {float(v_hw['common_mae']):.1f} for "
                    f"Holt-Winters and {float(v_sn['common_mae']):.1f} for Seasonal Naive.",
                ),
                (
                    "Quick to run",
                    f"{float(v_lgb['runtime_seconds']):.1f} seconds for the 28 days, against "
                    f"{float(v_hw['runtime_seconds']):.0f} seconds for Holt-Winters.",
                ),
                ("The trade-off", peak_text),
            ]
        )

    daily_err_df = load_split_daily_errors(split)
    by_day = daily_err_df.pivot(index="origin_date", columns="model", values="daily_mae").dropna()
    wins = int((by_day.idxmin(axis=1) == "lightgbm").sum())
    render_section(
        "Error by day",
        f"LightGBM had the lowest error on {wins} of {len(by_day)} days. "
        f"Its worst day averaged {by_day['lightgbm'].max():.0f} rentals an hour off, against "
        f"{by_day['holt_winters'].max():.0f} for Holt-Winters and {by_day['seasonal_naive'].max():.0f} for Seasonal Naive. "
        "Each model is scored here on the hours it could forecast.",
    )
    fig = go.Figure()
    for model in reversed(MODEL_ORDER):
        rows = daily_err_df.loc[daily_err_df["model"] == model]
        fig.add_trace(
            go.Scatter(
                x=rows["origin_date"], y=rows["daily_mae"], mode="lines", name=MODEL_DISPLAY_NAMES.get(model, model),
                line=dict(
                    color=MODEL_COLORS[model], width=4 if model == "lightgbm" else 2,
                    dash="dot" if model == "seasonal_naive" else "solid",
                ),
                connectgaps=False, customdata=rows["evaluable_hours"],
                hovertemplate="%{y:.1f} (%{customdata} of 24 hours scored)",
            )
        )
    fig.update_layout(
        **chart_layout(
            height=380,
            hovermode="x unified",
            xaxis=dict(type="date", tickformat="%-d %b", nticks=6, showgrid=False, tickfont=dict(size=14, color=COLORS["muted_dark"])),
            yaxis=dict(rangemode="tozero", nticks=6, gridcolor=COLORS["border"], tickfont=dict(size=14, color=COLORS["muted_dark"])),
        )
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    selection = load_selection_report()
    with st.expander("Selection record, coverage and tuning results"):
        st.markdown(html.escape(str(selection.get("selection_rationale", ""))))
        st.markdown("**Order of selection rules**")
        st.markdown("\n".join(str(c) for c in selection.get("selection_criteria", {}).get("hierarchy", [])))
        st.markdown("**Coverage and run time for the period shown**")
        st.dataframe(
            pd.DataFrame(
                {
                    "Model": comp_df["model"].map(lambda m: MODEL_DISPLAY_NAMES.get(m, m)),
                    "Hours forecast": comp_df["prediction_coverage"].map(lambda v: f"{float(v) * 100:.1f}%"),
                    "Hours scored": comp_df["evaluation_coverage"].map(lambda v: f"{float(v) * 100:.1f}%"),
                    "Run time (s)": comp_df["runtime_seconds"].map(lambda v: f"{float(v):.2f}"),
                }
            ),
            use_container_width=True,
            hide_index=True,
        )
        lgb_tuning_df, hw_tuning_df = load_tuning_tables()
        st.markdown("**LightGBM settings tried**")
        st.dataframe(lgb_tuning_df, use_container_width=True, hide_index=True)
        st.markdown("**Holt-Winters settings tried**")
        st.dataframe(hw_tuning_df, use_container_width=True, hide_index=True)
