import unittest

import pipeline
import smart_parser


class LockedShotTimelineTests(unittest.TestCase):
    def test_locked_numbered_clips_follow_sentences_with_comma_units_and_hook(self):
        sentences = [
            f"Kalimat {index}, bagian lanjutan selesai."
            for index in range(1, 10)
        ]
        words = []
        for sentence_index, sentence in enumerate(sentences):
            start = sentence_index * 1.5
            for token_index, token in enumerate(sentence.split()):
                unit = sentence_index * 2 + (1 if "," in token else 0)
                word_start = start + token_index * 0.1
                words.append({
                    "w": token,
                    "n": smart_parser._norm_token(token),
                    "s": sentence_index,
                    "u": unit,
                    "t0": word_start,
                    "t1": word_start + 0.08,
                })

        scene_pairs = [
            {"kalimat": sentence, "klip": f"{index:02d}_scene.mp4"}
            for index, sentence in enumerate(sentences, 1)
        ]
        clip_names = [
            "09_scene.mp4", "03_scene.mp4", "07_scene.mp4",
            "01_scene.mp4", "05_scene.mp4", "02_scene.mp4",
            "08_scene.mp4", "04_scene.mp4", "06_scene.mp4",
        ]
        clips = [
            {"name": name, "path": f"/media/{name}", "key": name, "dur": 30.0}
            for name in clip_names
        ]
        hook_lines = ["HOOK", "LINE"]

        shots = pipeline.build_shot_timeline(
            scene_pairs, words, 20.0, clips, 30, hook_lines=hook_lines,
        )

        self.assertEqual(shots[0]["clip"]["name"], "01_scene.mp4")
        self.assertEqual(shots[0]["t"], 0.0)
        self.assertEqual(
            [shot["clip"]["name"] for shot in shots],
            [f"{index:02d}_scene.mp4" for index in range(1, 10)],
        )
        self.assertLess(shots[1]["t"], 3.0)

    def test_short_clip_loops_without_replacing_locked_clip(self):
        words = [
            {"w": "Awal", "n": "awal", "s": 0, "t0": 0.0, "t1": 0.4},
            {"w": "Lanjut", "n": "lanjut", "s": 1, "t0": 4.0, "t1": 4.4},
        ]
        scene_pairs = [
            {"kalimat": "Awal", "klip": "01_short.mp4"},
            {"kalimat": "Lanjut", "klip": "02_long.mp4"},
        ]
        clips = [
            {"name": "02_long.mp4", "dur": 20.0},
            {"name": "01_short.mp4", "dur": 0.5},
        ]

        shots = pipeline.build_shot_timeline(scene_pairs, words, 10.0, clips, 30)

        self.assertEqual(shots[0]["clip"]["name"], "01_short.mp4")
        self.assertTrue(shots[0]["loop"])
        self.assertEqual(shots[0]["ss"], 0.0)
        self.assertEqual(shots[1]["clip"]["name"], "02_long.mp4")
        self.assertFalse(shots[1]["loop"])

    def test_adjacent_kinetic_and_map_tags_keep_map_after_hook_without_collision(self):
        parsed = smart_parser.parse_markup_tags(
            "[HOOK: AWAL|MENARIK] "
            "[KINETIC: LOKASI|DESA|KANEKES] "
            "[MAP: Desa Kanekes] Desa Kanekes menjadi pusat adat Baduy "
            "yang dikenal luas di wilayah tersebut."
        )
        self.assertIn("MAP", parsed["tags_found"])
        map_tag = next(
            overlay for overlay in parsed["overlays"] if overlay["_tag_type"] == "MAP"
        )
        self.assertEqual(map_tag["type"], "camera_beat")
        self.assertEqual(map_tag["label"], "DESA KANEKES")

        plan = smart_parser.merge_with_tags(
            {"scenes": [], "overlays": []},
            parsed,
        )
        self.assertIn("MAP", plan["markup_tags_found"])
        tokens = (
            "Desa Kanekes menjadi pusat adat Baduy yang dikenal luas di "
            "wilayah tersebut."
        ).split()
        words = [
            {
                "w": token,
                "n": smart_parser._norm_token(token),
                "s": 0,
                "u": index // 4,
                "t0": index * 0.45,
                "t1": index * 0.45 + 0.35,
            }
            for index, token in enumerate(tokens)
        ]
        dropped = []

        overlays = smart_parser.sync_overlays_for_plan(
            plan["overlays"],
            words,
            vo_dur=20.0,
            has_hook=True,
            has_cta=False,
            dropped_overlays=dropped,
        )

        map_overlay = next(overlay for overlay in overlays if overlay["_tag_type"] == "MAP")
        kinetic_overlay = next(
            overlay for overlay in overlays if overlay["_tag_type"] == "KINETIC"
        )
        self.assertGreaterEqual(map_overlay["t0"], 3.2)
        self.assertGreaterEqual(map_overlay["t1"] - map_overlay["t0"], 3.8)
        self.assertTrue(
            kinetic_overlay["t1"] + 6 / 30 <= map_overlay["t0"]
            or map_overlay["t1"] + 6 / 30 <= kinetic_overlay["t0"]
        )
        self.assertEqual(dropped, [])


if __name__ == "__main__":
    unittest.main()
