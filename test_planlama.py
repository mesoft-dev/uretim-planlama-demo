import unittest
from unittest.mock import patch

from main import ROOT, read_jobs, report, schedule
from planlama import Samples, circuit, couplings, cp_sat, finish, first_free, loads, qaoa


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.jobs = read_jobs(ROOT / "isler.json")
        self.d = list(self.jobs.values())

    def test_example(self):
        self.assertEqual(loads(self.d, first_free(self.d)), (190, 290))
        self.assertEqual(loads(self.d, cp_sat(self.d)), (240, 240))

    def test_exact_and_ising_agree_for_all_assignments(self):
        for d in ([7, 7], [2, 3, 8], [3, 4, 6, 8], self.d):
            best = min(finish(d, m) for m in range(1 << len(d)))
            self.assertEqual(finish(d, cp_sat(d)), best)
            for mask in range(1 << len(d)):
                z = [1 - 2 * ((mask >> i) & 1) for i in range(len(d))]
                cost = 1 + sum(w * z[i] * z[j] for i, j, w in couplings(d))
                a, b = loads(d, mask)
                self.assertAlmostEqual(cost, (a - b) ** 2 / sum(t*t for t in d))

    def test_circuit_and_sample(self):
        qc = circuit(8, couplings(self.d), [0.3, -0.2, 0.5, -0.1])
        self.assertEqual(qc.count_ops()["rzz"], 56)
        sample = qaoa(self.d, 256, 42)
        self.assertEqual(sum(sample.counts.values()), 256)
        self.assertIn(sample.best, sample.counts)
        self.assertEqual(finish(self.d, sample.best),
                         min(finish(self.d, m) for m in sample.counts))

    def test_schedule(self):
        jobs = {"ilk": 20, "ikinci": 5, "son": 45}
        self.assertEqual(list(schedule(jobs, 2)), [
            ("ilk", "A", "08:00", "08:20", 20),
            ("ikinci", "B", "08:00", "08:05", 5),
            ("son", "A", "08:20", "09:05", 45),
        ])

    def test_report_when_sample_misses_optimum(self):
        with patch("main.qaoa", return_value=Samples(0, {0: 1}, 1)):
            output = report(self.jobs, 1, 42, 1)
        self.assertIn("50 dakika (%17.2)", output)
        self.assertIn("fark 240 dakika", output)
        self.assertIn("0 tanesi (%0.00)", output)


if __name__ == "__main__":
    unittest.main()
