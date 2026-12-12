"""Command-line entry point for dashboard MVP data verification."""

from importlib import import_module


if __name__ == "__main__":
    verifier = import_module("snf_quality_intelligence.dashboard_mvp_verification")
    raise SystemExit(verifier.main())
