import os
import tempfile
import unittest

import config
from remotion_builder import prepare_remotion_project


class VoxThemeTests(unittest.TestCase):
    def test_remotion_project_prepares_for_vox_and_existing_themes(self):
        for theme in ("vox", "bumi", "hutan"):
            with self.subTest(theme=theme), tempfile.TemporaryDirectory() as remo_dir:
                prepare_remotion_project(remo_dir, theme=theme)

                overlay_path = os.path.join(remo_dir, "src", "Overlay.tsx")
                with open(overlay_path, encoding="utf-8") as overlay_file:
                    overlay = overlay_file.read()

                self.assertIn("VoxPaperCanvas", overlay)
                self.assertIn("VoxHighlighter", overlay)
                self.assertIn("VoxNewsCard", overlay)
                self.assertIn('theme.name === "vox"', overlay)
                self.assertTrue(os.path.isfile(os.path.join(remo_dir, "package.json")))

    def test_vox_palette_and_sfx_are_theme_specific(self):
        palette = config.THEMES["vox"]
        self.assertEqual(palette["g"], (246, 241, 227))
        self.assertEqual(palette["d"], (24, 24, 24))
        self.assertEqual(palette["a"], (255, 230, 0))
        self.assertEqual(palette["red"], (230, 57, 70))
        self.assertEqual(config.SFX_VOX_BY_TYPE["kinetic_typo"], "click")
        self.assertEqual(config.SFX_VOX_BY_TYPE["marker_quote"], "paper")
        self.assertEqual(config.SFX_VOX_BY_TYPE["stat_counter"], "ding")


if __name__ == "__main__":
    unittest.main()
