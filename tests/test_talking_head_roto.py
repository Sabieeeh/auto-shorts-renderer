import tempfile
import unittest
from pathlib import Path

from remotion_builder import prepare_remotion_project
from roto_helper import export_rvm_assets


class TalkingHeadRotoTests(unittest.TestCase):
    def test_rvm_export_rejects_invalid_settings_before_loading_models(self):
        with self.assertRaises(ValueError):
            export_rvm_assets("input.mp4", "output.webm", "voice.mp3", "unknown")
        with self.assertRaises(ValueError):
            export_rvm_assets(
                "input.mp4", "output.webm", "voice.mp3", downsample_ratio=0.4
            )
        with self.assertRaises(ValueError):
            export_rvm_assets(
                "input.mp4", "output.webm", "voice.mp3",
                green_spill_suppression=1.1,
            )

    def test_remotion_project_includes_conditional_roto_components(self):
        with tempfile.TemporaryDirectory() as remo_dir:
            prepare_remotion_project(remo_dir)

            root = Path(remo_dir, "src", "Root.tsx").read_text(encoding="utf-8")
            overlay = Path(remo_dir, "src", "Overlay.tsx").read_text(encoding="utf-8")
            roto = Path(remo_dir, "src", "TalkingHeadRoto.tsx").read_text(encoding="utf-8")
            backdrop = Path(remo_dir, "src", "AnimatedBackdrop.tsx").read_text(encoding="utf-8")

        self.assertIn("hasTalkingHead: false", root)
        self.assertIn("hasTalkingHead ? talkingHeadRanges.map", overlay)
        self.assertIn('type Mode = "hero" | "corner";', roto)
        self.assertIn('config: {damping: 16, stiffness: 110, mass: 0.8}', roto)
        self.assertIn("muted", roto)
        self.assertIn("transparent", roto)
        self.assertIn("drop-shadow(0px 14px 28px rgba(0, 0, 0, 0.55))", roto)
        self.assertIn("[1, 1.06]", backdrop)
        self.assertIn('blur(14px) brightness(0.62)', backdrop)
        self.assertLess(overlay.index("<AnimatedBackdrop"), overlay.index("{overlayLayer}"))
        self.assertLess(overlay.index("{overlayLayer}"), overlay.index("<TalkingHeadRoto"))
        self.assertLess(overlay.index("<TalkingHeadRoto"), overlay.index("<Caps"))

    def test_roto_video_is_copied_only_when_provided(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            source = Path(tmp_dir, "roto_fg.webm")
            source.write_bytes(b"alpha video")
            with tempfile.TemporaryDirectory() as remo_dir:
                prepare_remotion_project(remo_dir, roto_video_path=str(source))
                copied = Path(remo_dir, "public", "roto_fg.webm")
                self.assertTrue(copied.is_file())
                self.assertEqual(copied.read_bytes(), source.read_bytes())

            with tempfile.TemporaryDirectory() as remo_dir:
                prepare_remotion_project(remo_dir)
                self.assertFalse(Path(remo_dir, "public", "roto_fg.webm").exists())


if __name__ == "__main__":
    unittest.main()
