import unittest

from main import ROOT, read_jobs
from sevkiyat import DEADLINE, delivery, solve


class ShipmentTests(unittest.TestCase):
    def test_delivery(self):
        self.assertEqual(delivery(DEADLINE), "Tam zamanında")
        self.assertEqual(delivery(240), "15 dk erken")
        self.assertEqual(delivery(270), "15 dk geç")

    def test_showcase(self):
        rows, report = solve(read_jobs(ROOT / "partiler.json"))
        self.assertEqual([r[1] for r in rows], [310, 270, 240, 240])
        self.assertIn("30 dakika", report)
        self.assertIn("OR-Tools · optimum", report)
