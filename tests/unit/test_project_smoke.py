from snf_quality_intelligence import __version__


def test_project_package_exposes_version() -> None:
    assert __version__ == "0.1.0"
