import unittest

from chroniclex.storyboard import align_script, build_plan, captions_from_words, _manifest_scenes


class StoryboardTests(unittest.TestCase):
    def test_storyboard_follows_semantic_sentences_and_covers_audio(self):
        text = (
            "Divers descend to a shipwreck. They uncover an ancient bronze mechanism. "
            "Its gears predict eclipses."
        )
        tokens = text.split()
        words = [
            {"text": word, "start": index * 0.6, "end": index * 0.6 + 0.45}
            for index, word in enumerate(tokens)
        ]
        plan = build_plan(8.0, {"text": text, "words": words}, None, batch_frames=60)
        self.assertEqual(plan["scenes"][0]["start"], 0.0)
        self.assertEqual(plan["scenes"][-1]["end"], 8.0)
        self.assertGreaterEqual(len(plan["scenes"]), 2)
        self.assertEqual(plan["frame_count"], 240)
        self.assertEqual(plan["batches"][-1]["end_frame"], 240)
        self.assertTrue(any(scene["setting"] == "underwater" for scene in plan["scenes"]))
        self.assertTrue(any(scene["action"] == "discover" for scene in plan["scenes"]))

    def test_script_alignment_keeps_word_times_and_interpolates_missing_tokens(self):
        recognized = [
            {"text": "the", "start": 0.1, "end": 0.2},
            {"text": "ancient", "start": 0.3, "end": 0.6},
            {"text": "gear", "start": 0.7, "end": 1.0},
        ]
        aligned = align_script("The old ancient gear turns.", recognized, 2.0)
        self.assertEqual(len(aligned), 5)
        self.assertAlmostEqual(aligned[0]["start"], 0.1)
        self.assertTrue(all(word["end"] > word["start"] for word in aligned))

    def test_caption_chunks_remain_readable_and_timed(self):
        words = [
            {"text": word, "start": index * 0.35, "end": index * 0.35 + 0.25}
            for index, word in enumerate("A short caption phrase should remain readable".split())
        ]
        cues = captions_from_words(words, 5.0, max_chars=24, max_words=4)
        self.assertGreater(len(cues), 1)
        self.assertTrue(all(len(cue["text"]) <= 24 for cue in cues))
        self.assertTrue(all(cue["end"] > cue["start"] for cue in cues))

    def test_manifest_must_cover_timeline_without_overlaps_or_gaps(self):
        manifest = {"scenes": [
            {"start": 0, "end": 1, "description": "First shot"},
            {"start": 1.2, "end": 2, "description": "Second shot"},
        ]}
        with self.assertRaisesRegex(ValueError, "without gaps"):
            _manifest_scenes(manifest, 2.0, 30)


if __name__ == "__main__":
    unittest.main()
