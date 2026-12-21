"""Read the default Marble viewport matrix; preserve historic study scope."""
import json
from pathlib import Path

PROFILE_FILE = Path(__file__).resolve().parents[2] / "design-system/viewports.json"
LEGACY_VIEWPORTS = (
    {"id": "desktop", "width": 1280, "height": 900},
    {"id": "phone", "width": 390, "height": 844},
)


def load_viewport_profiles():
    return json.loads(PROFILE_FILE.read_text())["profiles"]


def embedded_profiles():
    return [profile for profile in load_viewport_profiles() if profile["id"] not in {"desktop", "phone"}]


def profile_instruction(profiles):
    extra = [profile for profile in profiles or () if profile["id"] not in {"desktop", "phone"}]
    if not extra:
        return ""
    sizes = ", ".join(f'{profile["id"]} {profile["width"]}×{profile["height"]}' for profile in extra)
    return (f"\nAlso support these coding-agent browser panes: {sizes} CSS pixels. "
            "Budget height as well as width, keep frequent controls and complementary information "
            "accessible, and use local scrolling or a compact context summary when necessary. "
            "Keep desktop pointer and keyboard interaction in docked panes.\n")
