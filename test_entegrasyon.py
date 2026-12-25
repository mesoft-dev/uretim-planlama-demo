"""Müşteri uyarlaması için çalıştırılabilir kullanım örnekleri."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from main import read_jobs
from mes_ornegi import sureleri_hesapla, vardiya_planla
from planlama import planla


class IntegrationTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).with_name("ornek_vardiya.json")
        self.veri = json.loads(path.read_text(encoding="utf-8-sig"))

    def test_example(self):
        self.assertEqual(sureleri_hesapla(self.veri["emirler"]), {
            "IE-101": 30, "IE-102": 45, "IE-103": 30, "IE-104": 75,
        })
        result = vardiya_planla(self.veri)
        self.assertEqual((result["bitis"], result["kalan_dk"]), ("09:15", 0))
        first = vardiya_planla(self.veri, "ilk_bosalan")
        self.assertEqual((first["bitis"], first["kalan_dk"]), ("09:30", -15))

    def test_each_job_appears_once_and_lines_do_not_overlap(self):
        for method in ("or_tools", "ilk_bosalan", "qaoa"):
            with self.subTest(method=method):
                result = vardiya_planla(self.veri, method)
                self.assertEqual(json.loads(json.dumps(result)), result)
                ends = dict.fromkeys(self.veri["hatlar"], self.veri["baslangic"])
                codes = []
                for row in result["cizelge"]:
                    codes.append(row["is_emri"])
                    self.assertEqual(row["baslangic"], ends[row["hat"]])
                    ends[row["hat"]] = row["bitis"]
                self.assertCountEqual(codes, [r["is_emri"] for r in self.veri["emirler"]])
                self.assertEqual(max(ends.values()), result["bitis"])
                self.assertEqual(sum(result["hat_yukleri_dk"].values()), 180)

    def test_midnight_and_optional_target(self):
        jobs = {"A": 60, "B": 25}
        result = planla(jobs, baslangic="23:30", hedef="00:45")
        self.assertEqual(result["bitis"], "+1g 00:30")
        self.assertEqual(result["kalan_dk"], 15)
        self.assertIsNone(planla(jobs)["kalan_dk"])

    def test_ceil_once_per_order(self):
        rows = [{"is_emri": "K", "adet": 121, "cevrim_sn": 15}]
        self.assertEqual(sureleri_hesapla(rows), {"K": 31})

    def test_duplicate_orders(self):
        self.veri["emirler"][1]["is_emri"] = " IE-101 "
        with self.assertRaisesRegex(ValueError, "IE-101"):
            vardiya_planla(self.veri)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "isler.json"
            path.write_text('{"A": 1, "A": 2, "B": 3}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Tekrarlanan"):
                read_jobs(path)

    def test_invalid_input(self):
        for args in ({"hatlar": ["A", "A"]}, {"baslangic": "24:30"},
                     {"hedef": "abc"}, {"yontem": "x"}):
            with self.subTest(args=args), self.assertRaises(ValueError):
                planla({"K": 1, "L": 20}, **args)
        for value in (0, -1, True, 12.5, "30"):
            self.veri["emirler"][0]["adet"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                vardiya_planla(self.veri)
        with self.assertRaises(ValueError):
            planla({str(i): 1 for i in range(13)})


if __name__ == "__main__":
    unittest.main()
