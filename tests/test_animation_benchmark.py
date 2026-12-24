import unittest

from benchmarks.render_animation_benchmark import build_benchmark_plan


class AnimationBenchmarkTests(unittest.TestCase):
    def test_plan_covers_short_narration_with_parallel_recoverable_batches(self):
        plan, matrix, metadata = build_benchmark_plan(7.5)

        self.assertEqual(plan["frame_count"], 90)
        self.assertEqual(plan["output_frame_count"], 225)
        self.assertEqual(len(matrix["include"]), 4)
        self.assertEqual(
            [(batch["start"], batch["end"]) for batch in matrix["include"]],
            [(1, 24), (25, 48), (49, 72), (73, 90)],
        )
        self.assertEqual(matrix["include"][-1]["end"], plan["frame_count"])
        self.assertEqual(metadata["batch_count"], len(matrix["include"]))

    def test_animation_beats_continue_in_the_same_underwater_story_world(self):
        plan, _matrix, _metadata = build_benchmark_plan(7.5)
        first, second = plan["scenes"]

        self.assertEqual(first["setting"], "underwater")
        self.assertEqual(first["action"], "walk")
        self.assertEqual(second["setting"], "underwater")
        self.assertEqual(second["action"], "lift")
        self.assertEqual(first["end_frame"] + 1, second["start_frame"])
        self.assertEqual(second["end_frame"], plan["frame_count"])
        self.assertIn("reacts in awe", second["description"])


if __name__ == "__main__":
    unittest.main()
