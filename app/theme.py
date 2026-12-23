"""Design tokens, shared chart layout, small HTML helpers and global CSS."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

# Hi-vis yellow ("move") is reserved for one meaning: move bikes in this window.
COLORS = {
    "surface": "#FFFFFF",
    "panel": "#F2F5F1",
    "ink": "#13231B",
    "muted": "#66756C",
    "muted_dark": "#46554C",
    "border": "#DDE4DE",
    "border_strong": "#B4C1B8",
    "teal": "#0B6B45",
    "blue": "#3F6FB0",
    "slate": "#8A968F",
    "move": "#FFD21F",
    "green": "#0B6B45",
    "green_bg": "#E6F2EB",
    "amber": "#8A5A00",
    "amber_bg": "#FFF6D6",
    "red": "#B5432F",
    "red_bg": "#FBECE8",
    "neutral_bg": "#F2F5F1",
}

MODEL_COLORS = {
    "lightgbm": COLORS["teal"],
    "holt_winters": COLORS["blue"],
    "seasonal_naive": COLORS["slate"],
}


def chart_layout(**overrides: Any) -> dict[str, Any]:
    """Return the Plotly layout every chart shares."""
    layout: dict[str, Any] = dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Public Sans, sans-serif", size=14, color=COLORS["ink"]),
        margin=dict(l=4, r=8, t=30, b=4),
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0.0,
            font=dict(size=14, color=COLORS["ink"]), bgcolor="rgba(0,0,0,0)",
        ),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=COLORS["border_strong"], font=dict(size=14, color=COLORS["ink"])),
    )
    layout.update(overrides)
    return layout


def keep_choice(key: str, default: Any) -> None:
    """Restore a widget choice after visiting another page. Call before the widget."""
    if key not in st.session_state:
        st.session_state[key] = st.session_state.get(f"kept_{key}", default)


def store_choice(key: str) -> None:
    """Remember a widget choice. Call after the widget."""
    st.session_state[f"kept_{key}"] = st.session_state[key]


def reliability_badge_colors(status: str) -> tuple[str, str]:
    """Return (text_color, background_color) for a reliability status string."""
    lower = (status or "").lower()
    if "normal" in lower:
        return COLORS["green"], COLORS["green_bg"]
    if "caution" in lower or "holiday" in lower or "clipped" in lower or "sparse" in lower:
        return COLORS["amber"], COLORS["amber_bg"]
    if "less" in lower or "reduced" in lower or "unavailable" in lower or "missing" in lower or "failed" in lower:
        return COLORS["red"], COLORS["red_bg"]
    return COLORS["ink"], COLORS["neutral_bg"]


def render_status(label: str, text_color: str) -> str:
    """Return a status as plain colored text."""
    return f'<span style="font-weight:600;color:{text_color};">{html.escape(label)}</span>'


def render_page_title(title: str, lead: str) -> None:
    """Render the page heading and its one-sentence lead."""
    st.markdown(
        f'<h1 class="bsd-h1">{html.escape(title)}</h1><p class="bsd-lead">{html.escape(lead)}</p>',
        unsafe_allow_html=True,
    )


def render_section(title: str, note: str = "") -> None:
    """Render a section heading with an optional plain-language finding."""
    note_html = f'<p class="bsd-note">{html.escape(note)}</p>' if note else ""
    st.markdown(f'<h2 class="bsd-section-title">{html.escape(title)}</h2>{note_html}', unsafe_allow_html=True)


def render_facts(rows: list[tuple[str, str]]) -> None:
    """Render label/explanation pairs as one quiet list."""
    body = "".join(
        f'<div class="bsd-fact"><div class="bsd-strong">{html.escape(k)}</div><div>{html.escape(v)}</div></div>'
        for k, v in rows
    )
    st.markdown(f'<div class="bsd-facts">{body}</div>', unsafe_allow_html=True)


def render_bars(rows: list[tuple[str, float | None, str, str, str]]) -> None:
    """Render bars on one shared scale: (label, value, shown value, color, note)."""
    largest = max([float(v) for _, v, _, _, _ in rows if v is not None] + [1.0])
    body = ""
    for label, value, shown, color, note in rows:
        width = 0.0 if value is None else max(float(value), 0.0) / largest * 100
        note_html = f'<div class="bsd-sub">{html.escape(note)}</div>' if note else ""
        body += (
            f'<div class="bsd-bar"><div class="bsd-bar-top"><span>{html.escape(label)}</span>'
            f'<span class="bsd-num">{html.escape(shown)}</span></div>'
            f'<div class="bsd-track"><i style="width:{width:.1f}%;background:{color};"></i></div>{note_html}</div>'
        )
    st.markdown(body, unsafe_allow_html=True)


def inject_global_styles() -> None:
    """Inject the shared CSS. Font, base colors and radius live in .streamlit/config.toml."""
    c = COLORS
    st.markdown(
        f"""
        <style>
        header[data-testid="stHeader"] {{ background: transparent; pointer-events: none; }}
        section[data-testid="stMain"] {{ overflow-x: clip; }}
        .block-container {{
            padding: 0 clamp(1rem, 3.5vw, 3.5rem) 3rem;
            max-width: 1360px;
        }}
        .bsd-h1 {{
            font-size: clamp(28px, 3vw, 40px) !important;
            font-weight: 680 !important;
            line-height: 1.12 !important;
            letter-spacing: -0.02em !important;
            padding: 0 !important;
            margin: 0 !important;
            text-wrap: balance;
        }}
        .bsd-lead {{
            font-size: 17px;
            line-height: 1.5;
            max-width: 82ch;
            text-wrap: pretty;
            color: {c["muted_dark"]};
            margin: 8px 0 10px !important;
        }}
        .bsd-section-title {{
            font-size: 21px !important;
            font-weight: 650 !important;
            line-height: 1.25 !important;
            letter-spacing: -0.01em !important;
            padding: 0 !important;
            margin: 26px 0 6px !important;
        }}
        .bsd-note {{
            font-size: 15px;
            line-height: 1.5;
            max-width: 76ch;
            text-wrap: pretty;
            color: {c["muted_dark"]};
            margin: 0 0 8px !important;
        }}
        .bsd-sub {{ font-size: 14px; line-height: 1.45; color: {c["muted_dark"]}; }}
        .bsd-strong {{ font-weight: 650; }}
        .bsd-num {{ font-weight: 680; font-variant-numeric: tabular-nums; }}
        label[data-testid="stWidgetLabel"] p {{ font-size: 14px; color: {c["muted_dark"]}; }}

        .bsd-plan {{
            background: {c["panel"]};
            border-radius: 10px;
            padding: 22px 22px 18px;
        }}
        .bsd-plan .bsd-section-title {{ margin-top: 0 !important; }}
        .bsd-move {{
            display: grid;
            grid-template-columns: 14px minmax(0, 1fr);
            gap: 0 14px;
            margin-top: 18px;
        }}
        .bsd-move > i {{ background: {c["move"]}; border-radius: 3px; }}
        .bsd-window {{
            font-size: 25px;
            font-weight: 700;
            line-height: 1.15;
            letter-spacing: -0.01em;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }}
        .bsd-move .bsd-for {{ font-size: 15px; line-height: 1.45; margin-top: 4px; }}

        .bsd-bar {{ margin: 14px 0 18px; }}
        .bsd-bar-top {{ display: flex; justify-content: space-between; align-items: baseline; gap: 12px; font-size: 16px; }}
        .bsd-bar-top .bsd-num {{ font-size: 21px; }}
        .bsd-track {{ height: 16px; margin: 5px 0; }}
        .bsd-track i {{ display: block; height: 100%; border-radius: 0 3px 3px 0; }}

        .bsd-fact {{ padding: 11px 0; font-size: 15px; line-height: 1.5; border-bottom: 1px solid {c["border"]}; }}
        .bsd-fact:last-child {{ border-bottom: 0; }}

        .bsd-timeline {{ display: flex; gap: 3px; height: 54px; margin: 12px 0 14px; }}
        .bsd-timeline i {{ border-radius: 3px; min-width: 8px; }}
        .bsd-periods {{ display: grid; grid-template-columns: 1.6fr 1fr 1fr; gap: 14px 28px; font-size: 15px; line-height: 1.5; }}
        .bsd-periods b::before {{
            content: "";
            display: inline-block;
            width: 12px;
            height: 12px;
            border-radius: 3px;
            margin-right: 8px;
            background: var(--swatch);
        }}

        .st-key-topbar {{
            background: #0D3325;
            width: 110vw !important;
            max-width: none !important;
            margin: 0 calc(50% - 55vw) 1.25rem;
            padding: 12px calc(55vw - 50%);
            gap: 10px 32px !important;
        }}
        div[data-testid="stElementContainer"]:has(> div style) {{ display: none; }}
        .st-key-topbar div[data-testid="stMarkdownContainer"] {{ margin: 0 !important; }}
        .bsd-brand {{
            color: #FFFFFF;
            font-size: 19px;
            font-weight: 700;
            line-height: 1.2;
            letter-spacing: -0.01em;
            white-space: nowrap;
        }}
        .st-key-topbar div[role="radiogroup"] {{ gap: 4px; flex-wrap: wrap; }}
        .st-key-topbar div[role="radiogroup"] label {{ min-height: 44px; padding: 10px 14px; border-radius: 7px; margin: 0; }}
        .st-key-topbar div[role="radiogroup"] label p {{ font-size: 16px; font-weight: 500; color: #FFFFFF; white-space: nowrap; }}
        .st-key-topbar div[role="radiogroup"] label > div > div:first-child:not([data-testid]) {{ display: none; }}
        .st-key-topbar div[role="radiogroup"] label:hover {{ background: #1B5140; }}
        .st-key-topbar div[role="radiogroup"] label:has(input:checked) {{ background: #FFFFFF; }}
        .st-key-topbar div[role="radiogroup"] label:has(input:checked) p {{ color: {c["teal"]}; font-weight: 650; }}
        .st-key-topbar div[role="radiogroup"] label:has(input:focus-visible) {{ outline: 2px solid #FFFFFF; outline-offset: 2px; }}

        .bsd-table {{ overflow-x: auto; }}
        .bsd-table table {{ width: 100%; border-collapse: collapse; font-size: 15px; font-variant-numeric: tabular-nums; }}
        .bsd-table th {{ text-align: left; font-weight: 650; }}
        .bsd-table th, .bsd-table td {{ padding: 9px 16px 9px 0 !important; border: 0 !important; border-bottom: 1px solid {c["border"]} !important; }}

        @media (max-width: 720px) {{
            .bsd-periods {{ grid-template-columns: 1fr; }}
            .bsd-plan {{ padding: 18px; }}
            .st-key-topbar {{ row-gap: 6px !important; }}
            .st-key-topbar div[role="radiogroup"] {{ margin-left: -9px; }}
            .st-key-topbar div[role="radiogroup"] {{ gap: 2px; flex-wrap: nowrap; }}
            .st-key-topbar div[role="radiogroup"] label {{ padding: 6px 9px; }}
            .st-key-topbar div[role="radiogroup"] label p {{ font-size: 14px; white-space: normal; line-height: 1.2; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )
