import importlib.util
from pathlib import Path
import unittest


SPEC = importlib.util.spec_from_file_location(
    "direction", Path(__file__).resolve().parents[1] / "design-system/direction.py"
)
direction = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(direction)


class DesignDirectionTest(unittest.TestCase):
    def setUp(self):
        self.brief = {
            "intent": "Find related events",
            "constraints": ["Keep keyboard navigation", "Keep outcome meanings"],
            "directions": [
                {
                    "name": name,
                    "reason": f"{name} supports the task",
                    "interaction": "Select a record to show its related events",
                    "choices": {"palette": ["navy", "ivory", "graphite"], "shape": ["square", "rounded"]},
                }
                for name in ("Archive", "Instrument")
            ],
        }

    def test_repeatable_and_only_uses_screened_options(self):
        result = direction.sample(self.brief, "product")
        self.assertEqual(result, direction.sample(self.brief, "product"))
        self.assertEqual(result["constraints"], self.brief["constraints"])
        for original, candidate in zip(self.brief["directions"], result["candidates"]):
            self.assertEqual(candidate["interaction"], original["interaction"])
            for axis, choice in candidate["aesthetics"].items():
                self.assertIn(choice, original["choices"][axis])

    def test_exploration_changes_aesthetics(self):
        profiles = {
            tuple(result["candidates"][0]["aesthetics"].values())
            for seed in range(12)
            for result in [direction.sample(self.brief, str(seed))]
        }
        self.assertGreater(len(profiles), 1)

    def test_interaction_is_not_an_aesthetic_choice(self):
        self.brief["directions"][0]["choices"]["interaction"] = ["random interaction"]
        with self.assertRaisesRegex(ValueError, "aesthetic axes"):
            direction.sample(self.brief, "product")

    def test_visual_families_are_screened_and_distinct_before_repeating(self):
        products = ["workshop", "archive", "network"]
        families = ["dark-neutral", "split-contrast", "light-chromatic"]
        result = direction.sample_families(products, "cohort", families)
        self.assertEqual(result, direction.sample_families(list(reversed(products)), "cohort", families))
        self.assertEqual(set(result.values()), set(families))
        self.assertEqual(len(set(result.values())), len(products))
        with self.assertRaises(ValueError):
            direction.sample_families(products, "cohort", ["arbitrary-theme"])
