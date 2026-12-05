import unittest
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

project_root = str(Path(__file__).resolve().parents[1])
sys.path.insert(0, project_root)
try:
    from remotion_builder import prepare_remotion_project
    from studio_adapter import build_studio_props, studio_overlay_indices
finally:
    sys.path.remove(project_root)


class StudioAdapterTests(unittest.TestCase):
    def test_maps_supported_overlays_and_leaves_unknown_types_out(self):
        overlays = [
            {
                "type": "floating_card",
                "t0": 1,
                "t1": 4,
                "badge": "FAKTA",
                "value": "250",
                "label": "KELUARGA",
            },
            {"type": "draw_on", "shape": "circle", "t0": 5, "t1": 7},
            {
                "type": "stat_counter",
                "value": 250,
                "prefix": "~",
                "suffix": "+",
                "label": "KELUARGA",
                "t0": 8,
                "t1": 10,
            },
            {"type": "marker_quote", "text": "tetap di layer lama", "t0": 11, "t1": 13},
        ]

        props = build_studio_props(overlays, 20, 30, "short")
        elements = props["scenes"][0]["elements"]

        self.assertEqual(set(props), {"format", "fps", "scenes", "preview"})
        self.assertEqual([element["type"] for element in elements], ["card", "focus", "stat"])
        self.assertEqual(elements[0]["headline"], "250")
        self.assertEqual(elements[0]["lines"], ["KELUARGA"])
        self.assertEqual(elements[2]["value"], "~250+")
        self.assertEqual(studio_overlay_indices(overlays, 20), [0, 1, 2])

    def test_caps_overlap_and_varies_placement(self):
        overlays = [
            {"type": "floating_card", "value": "A", "t0": 0, "t1": 5},
            {"type": "draw_on", "shape": "circle", "t0": 1, "t1": 6},
            {
                "type": "kinetic_typo",
                "_fixed": True,
                "lines": ["HOOK"],
                "t0": 2,
                "t1": 4,
            },
            {"type": "stat_counter", "value": 1, "label": "DATA", "t0": 6, "t1": 8},
        ]

        elements = build_studio_props(overlays, 10, 30, "short")["scenes"][0]["elements"]

        self.assertEqual([element["type"] for element in elements], ["card", "focus", "stat"])
        self.assertEqual(studio_overlay_indices(overlays, 10), [0, 1, 3])
        self.assertEqual([element["anchor"] for element in elements], ["tl", "tc", "tr"])
        self.assertEqual([element["rotate"] for element in elements], [-2, 1.5, -1])
        self.assertEqual(elements[0]["from"], "top")

    def test_prepare_remotion_project_leaves_studio_disabled_by_default(self):
        with patch.dict(os.environ):
            os.environ.pop("STUDIO_STYLE", None)
            with tempfile.TemporaryDirectory() as remo_dir:
                prepare_remotion_project(remo_dir)
                self.assertFalse(os.path.exists(os.path.join(remo_dir, "src", "studio")))
                self.assertFalse(os.path.exists(os.path.join(remo_dir, "src", "index-studio.ts")))

    def test_prepare_remotion_project_copies_studio_when_enabled(self):
        with patch.dict(os.environ, {"STUDIO_STYLE": "1"}):
            with tempfile.TemporaryDirectory() as remo_dir:
                prepare_remotion_project(remo_dir)
                studio_dir = os.path.join(remo_dir, "src", "studio")
                self.assertTrue(os.path.isfile(os.path.join(studio_dir, "StudioOverlay.tsx")))
                self.assertTrue(os.path.isfile(os.path.join(remo_dir, "src", "index-studio.ts")))
                self.assertFalse(os.path.exists(os.path.join(studio_dir, "CLAUDE.md")))


if __name__ == "__main__":
    unittest.main()