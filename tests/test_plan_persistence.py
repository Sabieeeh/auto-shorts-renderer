import json
import importlib
import os
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

import pipeline
import smart_parser
from telegram_helper import send_approval_card


def _load_plan_state_reader():
    drive_stub = types.ModuleType("drive_helper")
    for name in (
        "get_drive_service", "find_folder", "download_project_assets",
        "download_file", "list_folder_files", "upload_or_update_file",
    ):
        setattr(drive_stub, name, lambda *args, **kwargs: None)

    previous_main = sys.modules.pop("main", None)
    try:
        with patch.dict(sys.modules, {"drive_helper": drive_stub}):
            module = importlib.import_module("main")
            return module._load_downloaded_plan_state
    finally:
        sys.modules.pop("main", None)
        if previous_main is not None:
            sys.modules["main"] = previous_main


class PlanPersistenceTests(unittest.TestCase):
    def test_render_state_falls_back_when_downloaded_plan_is_empty(self):
        load_plan_state = _load_plan_state_reader()
        with tempfile.TemporaryDirectory() as proj_dir:
            with open(os.path.join(proj_dir, "plan.json"), "w", encoding="utf-8"):
                pass
            with open(os.path.join(proj_dir, "plan_state.json"), "w", encoding="utf-8") as file:
                json.dump({"plan_mode": "LONG"}, file)

            state = load_plan_state(proj_dir, ["plan.json", "plan_state.json"])

        self.assertEqual(state["plan_mode"], "LONG")

    def test_render_state_does_not_use_plan_file_not_downloaded_this_run(self):
        load_plan_state = _load_plan_state_reader()
        with tempfile.TemporaryDirectory() as proj_dir:
            with open(os.path.join(proj_dir, "plan.json"), "w", encoding="utf-8") as file:
                json.dump({"plan_mode": "SHORT"}, file)

            with self.assertRaises(FileNotFoundError):
                load_plan_state(proj_dir, [])

    def test_numbered_footage_is_sorted_and_bypasses_claude_matching(self):
        with tempfile.TemporaryDirectory() as proj_dir:
            names = ["02_rumah.mp4", "09_akhir.mp4", "01_hutan.mp4"]
            clips = []
            for name in names:
                path = os.path.join(proj_dir, name)
                with open(path, "wb") as file:
                    file.write(b"footage")
                clips.append({"name": name, "path": path, "frames": []})

            scenes = [
                {"narasi": "Kalimat satu.", "keyword_cari": "satu"},
                {"narasi": "Kalimat dua.", "keyword_cari": "dua"},
                {"narasi": "Kalimat tiga.", "keyword_cari": "tiga"},
            ]
            with patch.dict(os.environ, {"USE_API": "1"}), \
                 patch("pipeline._gemini_vision_label", return_value=None), \
                 patch("pipeline._call_claude_api", side_effect=AssertionError("Claude harus dilewati")):
                pipeline.run_auto_broll(
                    object(), clips, [], [], proj_dir, scenes=scenes
                )

            with open(os.path.join(proj_dir, "scene_pairs.json"), encoding="utf-8") as file:
                pairs = json.load(file)

        self.assertEqual(
            [pair["klip"] for pair in pairs],
            ["01_hutan.mp4", "02_rumah.mp4", "09_akhir.mp4"],
        )

    def test_footage_number_requires_prefix_from_01_to_09(self):
        self.assertEqual(smart_parser.numbered_footage_number("01_scene.mp4"), 1)
        self.assertEqual(smart_parser.numbered_footage_number("folder/09_scene.mp4"), 9)
        self.assertEqual(smart_parser.numbered_footage_number("10_scene.mp4"), 10)
        self.assertEqual(smart_parser.numbered_footage_number("1_scene.mp4"), 1)

    def test_clip_edit_updates_persisted_scene_pair(self):
        state = {
            "scene_pairs": [{"no": 1, "kalimat": "Kalimat satu.", "klip": "01_lama.mp4"}],
            "clip_hints": {"kalimat satu": "01_lama.mp4"},
            "usable_names": ["01_lama.mp4", "01_baru.mp4"],
        }

        pipeline.apply_edit_command(state, "/klip PROYEK | 1=01_baru.mp4")

        self.assertEqual(state["scene_pairs"][0]["klip"], "01_baru.mp4")
        self.assertEqual(state["clip_hints"]["kalimat satu"], "01_baru.mp4")

    def test_approval_preview_reads_scene_pairs_and_overlays_from_plan_file(self):
        persisted_plan = {
            "folder_name": "PROYEK",
            "scene_pairs": [{"no": 1, "kalimat": "Kalimat tersimpan.", "klip": "01_video.mp4"}],
            "overlays": [{
                "type": "kinetic_typo", "trigger": "kalimat tersimpan",
                "lines": ["RENCANA", "TERSIMPAN"],
            }],
            "clip_hints": {},
            "usable_names": ["01_video.mp4"],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            plan_path = os.path.join(temp_dir, "plan.json")
            with open(plan_path, "w", encoding="utf-8") as file:
                json.dump(persisted_plan, file)

            with patch("telegram_helper.send_message") as send:
                send_approval_card(
                    "123",
                    {"folder_name": "SALAH", "scene_pairs": [], "overlays": []},
                    plan_path=plan_path,
                )

        message = send.call_args.args[1]
        self.assertIn("Kalimat tersimpan.", message)
        self.assertIn("01_video.mp4", message)
        self.assertIn("RENCANA / TERSIMPAN", message)
        self.assertNotIn("SALAH", message)

    def test_preview_only_card_has_no_render_actions(self):
        with patch("telegram_helper.send_message") as send:
            send_approval_card(
                "123",
                {"folder_name": "PROYEK"},
                include_actions=False,
            )

        self.assertIsNone(send.call_args.kwargs["reply_markup"])
        message = send.call_args.args[1]
        self.assertIn("plan.json tersimpan", message)
        self.assertNotIn("tekan tombol", message)


if __name__ == "__main__":
    unittest.main()
