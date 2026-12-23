"""Whole-day totals for Daily Planning."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from app.theme import COLORS, render_bars, render_section


def _fmt_num(val: float | int | None, decimals: int = 0) -> str:
    if val is None or pd.isna(val):
        return "Unavailable"
    if decimals == 0:
        return f"{val:,.0f}"
    return f"{val:,.{decimals}f}"


def compute_actual_daily_summary(hourly_df: pd.DataFrame) -> tuple[float | None, int, list[str]]:
    """Return (observed_sum_or_none, observed_hour_count, missing_hour_labels)."""
    avail_mask = hourly_df["actual_available"].astype(bool)
    avail_count = int(avail_mask.sum())
    missing_labels = hourly_df.loc[~avail_mask, "hour_label"].tolist() if "hour_label" in hourly_df.columns else []
    if avail_count == 0:
        return None, 0, missing_labels
    observed_sum = float(hourly_df.loc[avail_mask, "actual"].sum())
    return observed_sum, avail_count, missing_labels


def render_summary_strip(
    hourly_df: pd.DataFrame,
    explanation: dict[str, Any],
) -> None:
    """Compare the day's forecast, a typical day and the actual total on one scale."""
    daily = explanation.get("daily_explanation", {})
    total = daily.get("predicted_daily_total")
    raw_total = daily.get("raw_predicted_daily_total")
    clipped = int(daily.get("clipped_hours_count", 0) or 0)
    hours = int(hourly_df["prediction_available"].sum())
    typical = daily.get("comparable_reference_total")
    diff = daily.get("difference_in_rentals")
    pct = daily.get("percentage_difference")
    similar_days = int(explanation.get("comparable_day_stats", {}).get("comparable_day_count", 0) or 0)
    actual, actual_hours, missing = compute_actual_daily_summary(hourly_df)

    finding = ""
    if diff is not None and pct is not None:
        word = "more" if diff >= 0 else "fewer"
        basis = "a typical day" if hours == 24 else f"the same {hours} hours of a typical day"
        finding = f"The forecast is {_fmt_num(abs(diff))} rentals ({abs(pct):.1f}%) {word} than {basis}."

    forecast_notes: list[str] = []
    if hours < 24:
        forecast_notes.append(f"Covers {hours} of 24 hours.")
    if clipped and raw_total is not None:
        forecast_notes.append(f"{clipped} negative hour(s) set to 0. The raw total is {_fmt_num(raw_total)}.")

    typical_note = f"Average of {similar_days} similar days" if typical is not None else "No similar days to compare"
    if typical is not None and hours < 24:
        typical_note += f", same {hours} hours"

    if actual is None:
        actual_note = "No hours observed"
    elif actual_hours < 24:
        actual_note = f"Covers {actual_hours} of 24 hours. Missing {', '.join(missing)}."
    elif hours == 24 and total is not None:
        gap = actual - float(total)
        actual_note = f"{_fmt_num(abs(gap))} {'more' if gap >= 0 else 'fewer'} than forecast"
    else:
        actual_note = "All 24 hours observed"

    render_section("The whole day", finding)
    render_bars(
        [
            ("Forecast", total, _fmt_num(total), COLORS["teal"], " ".join(forecast_notes)),
            ("Typical day", typical, _fmt_num(typical), COLORS["border_strong"], typical_note),
            ("What actually happened", actual, _fmt_num(actual), COLORS["ink"], actual_note),
        ]
    )
