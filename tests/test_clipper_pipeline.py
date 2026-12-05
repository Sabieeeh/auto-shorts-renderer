import json
import os
import tempfile
import unittest
from unittest.mock import patch

import clipper_pipeline
from remotion_builder import prepare_remotion_project
from telegram_helper import send_clipper_preview


class ClipperPipelineTests(unittest.TestCase):
    def test_scans_exactly_one_non_output_video_and_optional_notes(self):
        with tempfile.TemporaryDirectory() as proj_dir:
            for name in ("raw.MOV", "Clipper_old.mp4", "Short_old.mp4", "catatan.txt"):
                with open(os.path.join(proj_dir, name), "w", encoding="utf-8") as file:
                    file.write("Sumber: Kanal Pengguna" if name == "catatan.txt" else "")

            source = clipper_pipeline.scan_clipper_source(proj_dir)

        self.assertEqual(os.path.basename(source["video"]), "raw.MOV")
        self.assertIn("Sumber: Kanal Pengguna", source["notes"])

    def test_long_silence_is_removed_and_duration_is_capped_by_sentences(self):
        words = [
            {"w": "Satu.", "t0": 0.2, "t1": 0.5},
            {"w": "Dua.", "t0": 2.0, "t1": 2.4},
            {"w": "Tiga.", "t0": 70.0, "t1": 70.4},
        ]
        segments = clipper_pipeline._make_keep_segments(words, [[0, 2], [2, 3]], 72)

        self.assertEqual(len(segments), 3)
        self.assertLess(sum(s["end"] - s["start"] for s in segments), 3)
        dense_words = [
            {"w": f"Kata{i}.", "t0": float(i), "t1": float(i) + 0.8}
            for i in range(70)
        ]
        dense_segments = clipper_pipeline._make_keep_segments(
            dense_words, [[i, i + 1] for i in range(70)], 71
        )
        dense_duration = sum(s["end"] - s["start"] for s in dense_segments)
        self.assertLessEqual(dense_duration, 65.0)

    def test_edit_commands_update_each_supported_field(self):
        state = {"folder_name": "SABTU", "judul": [], "konteks": "", "sumber": ""}

        clipper_pipeline.apply_clipper_edit(state, "/judul SABTU | BARIS SATU | BARIS DUA")
        clipper_pipeline.apply_clipper_edit(state, "/konteks SABTU | Konteks ringkas.")
        clipper_pipeline.apply_clipper_edit(state, "/sumber SABTU | Sumber: Kanal")

        self.assertEqual(state["judul"], ["BARIS SATU", "BARIS DUA"])
        self.assertEqual(state["konteks"], "Konteks ringkas.")
        self.assertEqual(state["sumber"], "Sumber: Kanal")

    def test_generated_title_is_limited_to_two_short_lines(self):
        title = clipper_pipeline._short_title([
            "Judul ini terlalu panjang untuk baris pertama",
            "dan baris kedua yang juga terlalu panjang",
        ])

        self.assertLessEqual(len(title), 2)
        self.assertTrue(all(len(line) <= 26 for line in title))

    def test_build_plan_writes_clipper_state(self):
        with tempfile.TemporaryDirectory() as proj_dir, tempfile.TemporaryDirectory() as work_dir:
            source_path = os.path.join(proj_dir, "raw.mp4")
            open(source_path, "wb").close()
            words = [{"w": "Halo.", "n": "halo", "t0": 0.2, "t1": 0.6, "u": 0}]
            with patch("clipper_pipeline.subprocess.run"), \
                 patch("clipper_pipeline._transcribe_audio", return_value="Halo."), \
                 patch("clipper_pipeline._probe", return_value={"dur": 2.0}), \
                 patch("clipper_pipeline._align_whisper", return_value=(words, [[0, 1]], ["Halo."])), \
                 patch("clipper_pipeline._generate_copy", return_value={
                     "judul": ["HALO"], "konteks": "Konteks.", "sumber": "Sumber."
                 }):
                state = clipper_pipeline.build_clipper_plan(proj_dir, work_dir)

            state_path = os.path.join(proj_dir, "clipper_state.json")
            self.assertTrue(os.path.isfile(state_path))
            with open(state_path, encoding="utf-8") as file:
                persisted = json.load(file)
        self.assertEqual(persisted["judul"], state["judul"])
        self.assertEqual(persisted["keep_segments"], state["keep_segments"])

    def test_remotion_registers_clipper_without_removing_existing_overlay(self):
        with tempfile.TemporaryDirectory() as remo_dir:
            prepare_remotion_project(remo_dir)
            with open(os.path.join(remo_dir, "src", "Root.tsx"), encoding="utf-8") as file:
                root = file.read()
            with open(os.path.join(remo_dir, "src", "ClipperOverlay.tsx"), encoding="utf-8") as file:
                overlay = file.read()

        self.assertIn('id="Overlay"', root)
        self.assertIn('id="ClipperOverlay"', root)
        self.assertIn("calculateMetadata={({props}: any) => ({", root)
        self.assertIn("KONTEKS", overlay)
        self.assertIn("useCurrentFrame", overlay)

    def test_preview_card_contains_metadata_and_render_callback(self):
        from unittest.mock import patch

        state = {
            "folder_name": "SABTU", "judul": ["JUDUL UTAMA"],
            "konteks": "Konteks ringkas.", "sumber": "Sumber: Kanal",
            "duration_estimate": 42.0,
        }
        with patch("telegram_helper.send_message") as send:
            send_clipper_preview("123", state)

        args, kwargs = send.call_args
        self.assertIn("JUDUL UTAMA", args[1])
        self.assertIn("42.0 detik", args[1])
        self.assertEqual(
            kwargs["reply_markup"]["inline_keyboard"][0][0]["callback_data"],
            "clipper_render:SABTU",
        )


if __name__ == "__main__":
    unittest.main()