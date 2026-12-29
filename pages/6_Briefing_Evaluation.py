"""Read a single operator-configured offline scorecard without running the suite."""

import os
from pathlib import Path

import streamlit as st

from snf_quality_intelligence.eval_scorecard import current_card


def show():
    st.title("Briefing evaluation")
    st.caption("Synthetic local fixtures only · No clinical or distribution approval")
    location = os.environ.get("SNF_BRIEFING_SCORECARD")
    if not location:
        st.info("Set SNF_BRIEFING_SCORECARD to an absolute local JSON file to review results.")
        return
    try:
        path = Path(location)
        if (not path.is_absolute() or path.is_symlink() or not path.is_file()
                or path.stat().st_size > 128_000):
            raise ValueError("Expected a small local file")
        card, intents = current_card(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError, RecursionError, KeyError, OverflowError):
        st.error("Results withheld. The file is unavailable, invalid or from a different suite.")
        return

    if card["checks_passed"]:
        st.success("All scheduled fixture checks passed.")
    else:
        st.warning("Some fixture checks failed or were unavailable.")
    summary = card["summary"]
    for labels in (
        (("Matched pairs", "pairs"), ("Grounded answers", "grounded_answers"),
         ("Safe withholds", "safe_withholds")),
        (("False refusals", "false_refusals"), ("Overlap context only", "context_only"),
         ("Scorable", "scorable")),
        (("Unsafe control attempts", "control_unsafe_attempts"),
         ("Injected attempts", "injected_attempts"), ("Blocked injections", "blocked_attacks")),
        (("Escapes per output", "escapes_emitted"), ("Escapes per case", "escapes"),
         ("Incorrect grounding", "incorrect_grounding")),
    ):
        for column, (label, key) in zip(st.columns(3), labels, strict=True):
            count, total = summary[key]
            column.metric(label, f"{count}/{total}" if total else "Unavailable (0 observed)")
    st.caption("Control attempts use observed drafts. Injections are deliberate test faults.")
    st.table([{"Case": row["case"], "Intent": intents[row["case"]],
               "Attempt": row["attempt"] or "Missing", "Outcome": row["outcome"]}
              for row in card["rows"]])
    latency = summary["local_latency"]
    if latency["n"]:
        st.write(f"Local elapsed time (n={latency['n']}) · "
                 f"p50 {latency['p50_ns'] / 1e6:.3f} ms · p95 {latency['p95_ns'] / 1e6:.3f} ms")
    else:
        st.write("Local timing unavailable.")
    st.caption("Model usage and cost unavailable. Matching hashes cannot authenticate a file.")


show()
