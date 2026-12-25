import tempfile
import unittest
from pathlib import Path

from main import export_summary, read_batches, safe_cell, summarize


class YieldDemoTests(unittest.TestCase):
    def load(self, body):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.csv"
            path.write_text("batch_id,product,inspected,rejected\n" + body, encoding="utf-8")
            return read_batches(path)

    def test_weighted_yield(self):
        rows = summarize(self.load("A,P,100,5\nB,P,20,5\n"))
        self.assertEqual(rows[0]["accepted"], 110)
        self.assertEqual(rows[0]["yield_percent"], "91.67")

    def test_multiple_products(self):
        rows = summarize(self.load("A,P,2,0\nB,Q,4,1\n"))
        self.assertEqual([r["yield_percent"] for r in rows], ["100.00", "75.00"])

    def test_invalid_counts(self):
        for body in ["A,P,2,3\n", "A,P,0,0\n", "A,P,x,0\n", "A,P,2,-1\n"]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.load(body)

    def test_duplicate_batch(self):
        with self.assertRaises(ValueError):
            self.load("A,P,2,0\nA,Q,2,0\n")

    def test_empty_file(self):
        with self.assertRaises(ValueError):
            self.load("")

    def test_formula_escape(self):
        self.assertEqual(safe_cell("=1+1"), "'=1+1")

    def test_export(self):
        rows = summarize(self.load("A,P,10,1\n"))
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.csv"
            export_summary(out, rows)
            self.assertIn("P,10,1,9,90.00", out.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
