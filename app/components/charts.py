"""Primary 24-hour Plotly demand curve component."""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.theme import COLORS, chart_layout, render_section


def _add_move_windows(fig: go.Figure, peaks: list[dict[str, Any]]) -> None:
    """Shade the same move windows the schedule lists, joining windows that touch."""
    starts = sorted({int(p["hour"]) - 2 for p in peaks if int(p["hour"]) >= 2})
    spans: list[list[int]] = []
    for start in starts:
        if spans and start <= spans[-1][1]:
            spans[-1][1] = start + 1
        else:
            spans.append([start, start + 1])
    for start, end in spans:
        fig.add_vrect(x0=start, x1=end, fillcolor=COLORS["move"], opacity=0.55, line_width=0, layer="below")
        fig.add_annotation(
            x=(start + end) / 2, y=1, yref="paper", yanchor="bottom", text="Move bikes",
            showarrow=False, font=dict(size=14, color=COLORS["ink"]),
        )


def render_hourly_demand_chart(
    hourly_df: pd.DataFrame,
    explanation: dict[str, Any],
) -> None:
    """Render the 24-hour curve with move windows, peaks, gaps and clipped hours."""
    col_title, col_toggle = st.columns([2, 1], vertical_alignment="bottom")
    with col_title:
        render_section("Rentals expected each hour")
    with col_toggle:
        show_comp = st.checkbox("Show a typical day", value=True)

    fig = go.Figure()
    hours = hourly_df["hour"].astype(int)
    peaks = explanation.get("top_three_peaks", [])
    _add_move_windows(fig, peaks)

    if show_comp and hourly_df["comparable_mean"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=hours, y=hourly_df["comparable_mean"], mode="lines", name="Typical day",
                line=dict(color=COLORS["slate"], width=2, dash="dot"), connectgaps=False,
                hovertemplate="%{y:,.0f}",
            )
        )
    if hourly_df["actual"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=hours, y=hourly_df["actual"], mode="lines", name="Actual",
                line=dict(color=COLORS["ink"], width=1.6), connectgaps=False,
                hovertemplate="%{y:,.0f}",
            )
        )
    fig.add_trace(
        go.Scatter(
            x=hours, y=hourly_df["display_prediction"], mode="lines", name="Forecast",
            line=dict(color=COLORS["teal"], width=4), connectgaps=False,
            hovertemplate="%{y:,.0f}",
        )
    )

    if peaks:
        ordered = sorted(peaks, key=lambda p: int(p["hour"]))
        peak_hours = [int(p["hour"]) for p in ordered]
        values = {int(p["hour"]): float(p["predicted_rentals"]) for p in ordered}

        def is_labelled(hour: int) -> bool:
            """Neighbouring peaks share one label, on the higher of the two."""
            return values[hour] >= max(values.get(hour - 1, 0.0), values.get(hour + 1, 0.0))

        def label_position(hour: int) -> str:
            return "top left" if hour + 1 in values or hour > 20 else "top right" if hour - 1 in values else "middle right"

        fig.add_trace(
            go.Scatter(
                x=peak_hours, y=[p["predicted_rentals"] for p in ordered], mode="markers+text", name="Peak hours",
                marker=dict(size=13, color=COLORS["teal"], line=dict(width=3, color="#FFFFFF")),
                text=[f"<b> {values[h]:,.0f} </b>" if is_labelled(h) else "" for h in peak_hours],
                textposition=[label_position(h) for h in peak_hours], textfont=dict(size=16, color=COLORS["teal"]),
                hoverinfo="skip", showlegend=False,
            )
        )

    clipped_rows = hourly_df.loc[hourly_df["was_clipped"] == True]  # noqa: E712
    if not clipped_rows.empty:
        fig.add_trace(
            go.Scatter(
                x=clipped_rows["hour"].astype(int), y=clipped_rows["display_prediction"], mode="markers",
                name="Set to zero", marker=dict(size=9, color=COLORS["amber"], symbol="triangle-up"),
                customdata=clipped_rows["raw_prediction"].map(lambda v: f"{v:.1f}").tolist(),
                hovertemplate="model gave %{customdata}",
            )
        )

    candidates = [hourly_df["display_prediction"].max(), hourly_df["actual"].max()]
    if show_comp:
        candidates.append(hourly_df["comparable_mean"].max())
    y_max = max([float(v) for v in candidates if pd.notna(v)] + [10.0])

    ticks = list(range(0, 24, 4))
    fig.update_layout(
        **chart_layout(
            height=450,
            margin=dict(l=4, r=8, t=28, b=4),
            legend=dict(orientation="h", yanchor="top", y=-0.09, xanchor="left", x=0.0, font=dict(size=14)),
            hovermode="x unified",
            xaxis=dict(
                range=[-0.4, 23.4], tickvals=ticks, ticktext=[f"{h:02d}:00" for h in ticks],
                tickangle=0, showgrid=False, zeroline=False, tickfont=dict(size=14, color=COLORS["muted_dark"]),
            ),
            yaxis=dict(
                range=[0, y_max * 1.14], gridcolor=COLORS["border"], zerolinecolor=COLORS["border_strong"],
                nticks=6, tickfont=dict(size=14, color=COLORS["muted_dark"]),
            ),
        )
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    missing_pred_hrs = hourly_df.loc[~hourly_df["prediction_available"], "hour_label"].tolist()
    missing_act_hrs = hourly_df.loc[~hourly_df["actual_available"], "hour_label"].tolist()
    notes: list[str] = []
    if missing_pred_hrs:
        notes.append(
            f"No forecast for {', '.join(missing_pred_hrs)}."
        )
    if missing_act_hrs:
        notes.append(
            f"No actual count for {', '.join(missing_act_hrs)}."
        )
    if not clipped_rows.empty:
        clipped_hrs = ", ".join(clipped_rows["hour_label"].tolist())
        notes.append(
            f"The model went below zero at {clipped_hrs}. Those hours show as 0."
        )
    if notes:
        st.caption(" ".join(notes))
