import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from self_funding.ledger import add_cash_entry, add_opportunity, cash_summary, init_db, score_opportunity


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.patch = patch("self_funding.ledger.db_path", return_value=Path(self.temp.name) / "test.sqlite3")
        self.patch.start()
        init_db()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_score_range_and_risk_inversion(self):
        best = dict(demand=5, gap=5, build_cost=5, automation=5, recurring=5, market=5, risk=1)
        worst = dict(demand=1, gap=1, build_cost=1, automation=1, recurring=1, market=1, risk=5)
        self.assertEqual(score_opportunity(best), 100.0)
        self.assertEqual(score_opportunity(worst), 20.0)

    def test_cash_summary(self):
        data = dict(title="Test", customer="SMB", problem="Manual work", solution="Tool",
                    demand=3, gap=3, build_cost=3, automation=3, recurring=3, market=3, risk=3)
        oid = add_opportunity(data)
        add_cash_entry(oid, "revenue", 20, "USD", "Payment settled")
        add_cash_entry(oid, "cost", 5, "USD", "Hosting")
        row = cash_summary()[0]
        self.assertEqual(row["revenue"], 20)
        self.assertEqual(row["costs"], 5)
        self.assertEqual(row["net"], 15)


if __name__ == "__main__":
    unittest.main()
