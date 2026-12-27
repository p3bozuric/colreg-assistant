"""The model can only show a visual that is in the catalogue, and the frontend
can only draw one whose type and preset it knows."""

import re
from pathlib import Path

from src.data.visual_catalog import VISUAL_CATALOG, generate_catalog_reference, get_visual_by_id

VISUALS_DIR = Path(__file__).resolve().parents[2] / "frontend" / "components" / "visuals"
TYPES = {"vessel-lights", "day-shapes", "sound-signal", "morse-signal"}


def _preset_keys(filename: str, constant: str) -> set[str]:
    """Top-level keys of an exported preset object in a frontend component."""
    source = (VISUALS_DIR / filename).read_text(encoding="utf-8")
    body = source[source.index(f"export const {constant}"):]
    body = body[:body.index("\n};")]
    return set(re.findall(r'^  "?([\w-]+)"?: \{', body, re.MULTILINE))


def test_ids_match_types():
    for visual_id, config in VISUAL_CATALOG.items():
        assert config["type"] in TYPES, visual_id
        assert visual_id == visual_id.lower()
        assert visual_id.startswith(config["type"] + ":"), visual_id


def test_every_preset_exists_in_the_frontend():
    presets = {
        "vessel-lights": _preset_keys("VesselLights.tsx", "VESSEL_LIGHT_CONFIGS"),
        "day-shapes": _preset_keys("DayShapes.tsx", "DAY_SHAPE_CONFIGS"),
        "sound-signal": _preset_keys("SoundSignal.tsx", "FOG_SIGNALS"),
    }
    for visual_id, config in VISUAL_CATALOG.items():
        if config["type"] in presets:
            assert config["data"]["config"] in presets[config["type"]], visual_id


def test_prompt_reference_lists_only_usable_visuals():
    reference = generate_catalog_reference()
    for visual_id, config in VISUAL_CATALOG.items():
        assert (f"`{visual_id}`" in reference) == (not config["ignore_in_prompt"]), visual_id


def test_lookup_is_case_insensitive():
    assert get_visual_by_id("Vessel-Lights:Sailing") == VISUAL_CATALOG["vessel-lights:sailing"]
    assert get_visual_by_id("vessel-lights:nope") is None
