import tomllib
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[2]


def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return sum(x * y for x, y in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))


class ThemeContrast(TestCase):
    def test_body_navigation_and_links(self):
        theme = tomllib.loads((ROOT / ".streamlit/config.toml").read_text())["theme"]
        for palette in (theme, theme["sidebar"]):
            for foreground in ("textColor", "linkColor"):
                for background in ("backgroundColor", "secondaryBackgroundColor"):
                    a, b = sorted([luminance(palette[foreground]), luminance(palette[background])])
                    self.assertGreaterEqual((b + 0.05) / (a + 0.05), 4.5)


def test_published_fixture_displays_all_cases(monkeypatch):
    from streamlit.testing.v1 import AppTest

    card = ROOT / "docs/superpowers/evidence/2026-12-29-synthetic-paired-eval-scorecard.json"
    monkeypatch.setenv("SNF_BRIEFING_SCORECARD", str(card))
    app = AppTest.from_file(str(ROOT / "pages/6_Briefing_Evaluation.py")).run()
    assert not app.exception and not app.error
    assert any("NOT APPROVED FOR DISTRIBUTION" in item.value for item in app.markdown)
    assert [metric.value for metric in app.metric] == ["2/2", "2/2", "2/2"]
    assert len(app.table[0].value) == 9
    assert len(app.dataframe[0].value) == 9
