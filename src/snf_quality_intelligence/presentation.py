"""Shared, local-only presentation for the native multipage dashboard."""

from html import escape

import streamlit as st


def page_header(section: str) -> None:
    st.set_page_config(page_title=f"{section} · SNF Quality Intelligence", layout="wide")
    # Style only our own markup. Streamlit retains navigation and keyboard controls.
    st.html(f"""
        <style>
        .snf-header {{
            display:flex; flex-wrap:wrap; align-items:center; gap:.45rem .9rem;
            padding-bottom:.85rem; border-bottom:1px solid #cbd9e0;
            font-size:.875rem; line-height:1.5;
        }}
        .snf-header strong {{
            display:flex; align-items:center; gap:.65rem; letter-spacing:.01em;
        }}
        .snf-header strong::before {{
            content:""; width:.5rem; height:.5rem; border:4px solid #08756e;
            border-radius:50%; box-sizing:content-box;
        }}
        .snf-header span {{
            background:#e3f4ef; color:#095c55; font-weight:600;
            padding:.15rem .65rem; border-radius:1rem;
        }}
        </style>
        <div class="snf-header">
            <strong>SNF Quality Intelligence</strong><span>{escape(section)}</span>
        </div>
    """)
