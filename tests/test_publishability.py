from pathlib import Path

from app.scoring.publishability import classify_publishability, load_publishability_bands

CONFIG_PATH = Path(__file__).resolve().parents[1] / "app" / "config" / "publishability.yaml"


def test_default_bands_from_config():
    bands = load_publishability_bands(CONFIG_PATH)
    assert classify_publishability(10, bands) == "SKIP"
    assert classify_publishability(49, bands) == "SKIP"
    assert classify_publishability(50, bands) == "LOW_PRIORITY"
    assert classify_publishability(64, bands) == "LOW_PRIORITY"
    assert classify_publishability(65, bands) == "PUBLISHABLE"
    assert classify_publishability(79, bands) == "PUBLISHABLE"
    assert classify_publishability(80, bands) == "HIGH_PRIORITY"
    assert classify_publishability(100, bands) == "HIGH_PRIORITY"


def test_bands_are_config_editable(tmp_path):
    custom_config = tmp_path / "publishability.yaml"
    custom_config.write_text(
        """
bands:
  - max_score: 30
    label: SKIP
  - max_score: 100
    label: HIGH_PRIORITY
""",
        encoding="utf-8",
    )
    bands = load_publishability_bands(custom_config)
    assert classify_publishability(30, bands) == "SKIP"
    assert classify_publishability(31, bands) == "HIGH_PRIORITY"
