import unittest
from unittest.mock import patch

if __package__:
    from . import run
else:
    import run


def fixture(engine, ns=100, digest=42):
    return "".join(f"{work} {size} {ns} {digest}\n"
                   for work, size in reversed(run.CELLS)
                   if engine != "python" or work != "reserve")


class RunnerTests(unittest.TestCase):
    def test_fixed_matrix_and_reordered_output(self):
        self.assertEqual(len(run.parse_output("python", fixture("python"))), 16)
        self.assertEqual(len(run.parse_output("rx", fixture("rx"))), 20)
        for output in [fixture("python"), fixture("rx") + "mixed 16 100 42\n",
                       fixture("rx", ns=0), fixture("rx", digest="bad"), "wrong"]:
            with self.assertRaises(ValueError):
                run.parse_output("rx", output)

    def test_mismatch_in_last_python_round(self):
        with patch.object(run.subprocess, "check_output", side_effect=[
            *[fixture("rx")] * 6, fixture("python"), fixture("python", digest=43)
        ]):
            with self.assertRaisesRegex(ValueError, "digest"):
                run.collect(2, 1)

    def test_alternating_pairs_and_python_exclusion(self):
        calls = []

        def run_engine(command, text):
            name = next(k for k, v in run.COMMANDS.items() if command == v)
            calls.append(name)
            return fixture(name, {"rx": 5, "rust": 10, "python": 123456}[name])

        with patch.object(run.subprocess, "check_output", side_effect=run_engine):
            times, digests = run.collect(2, 1)
        self.assertEqual(calls, ["rust", "rx", "rust", "rx", "rx", "rust", "python", "python"])
        summary, cells = run.summarize(times, digests, 123, 20)
        self.assertEqual(summary, {"ratio": 2, "lower95": 2, "upper95": 2})
        self.assertEqual(cells[0]["ns"], {"rx": [5, 5], "rust": [10, 10], "python": [123456]})
        self.assertNotIn("python", next(c for c in cells if c["workload"] == "reserve")["ns"])

    def test_bootstrap_samples_whole_rounds_with_equal_cell_weights(self):
        # On each of three rounds half the cells are 4x faster and the rest
        # are 4x slower. With shared indices every resampled median has a
        # reciprocal partner, so the aggregate always equals 1.
        positive = {k: 16 if i % 2 else 1 for i, k in enumerate(run.CELLS)}
        negative = {k: 16 // v for k, v in positive.items()}
        constant = dict.fromkeys(run.CELLS, 4)
        data = {"rust": [positive, negative, positive], "rx": [constant] * 3}
        score, _ = run.summarize(data, constant, 0, 100)
        self.assertEqual(score, {"ratio": 1, "lower95": 1, "upper95": 1})

    def test_uses_median_of_paired_ratios(self):
        def row(n):
            return dict.fromkeys(run.CELLS, n)

        data = {"rust": [row(1), row(10), row(100)], "rx": [row(1), row(5), row(1000)]}
        summary, cells = run.summarize(data, row(1), 21, 100)
        self.assertEqual(summary["ratio"], 1)
        self.assertEqual(cells[0]["ratio"], 1)
        self.assertAlmostEqual(summary["lower95"], 0.1)
        self.assertAlmostEqual(summary["upper95"], 2)


if __name__ == "__main__":
    unittest.main()
