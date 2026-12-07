"""
test_marketmirror.py - Simple tests. Run with:  python -m unittest -v
"""

import os
import tempfile
import unittest

from analyzers import (Analyzer, AnomalyDetector, InvestorBehaviorAnalyzer, PriceAnomalyDetector,
                       StockStoryGenerator, TradeContextAnalyzer, VolatilityAnomalyDetector,
                       VolumeAnomalyDetector, find_anomalies)
from manager import MarketSystem
from models import Investor, MarketError, Transaction
from reports import investor_report, market_report, stock_report
from sample_data import create_sample_data
from storage import DataStorage


class BasicTests(unittest.TestCase):
    def setUp(self):
        self.system = MarketSystem()
        self.system.add_investor("I1", "Ali", 10000)
        self.system.add_stock("ABC", "ABC Corp", "Tech", 10)

    def test_validation(self):
        with self.assertRaises(MarketError):
            Investor("I1", "Test", -5)
        with self.assertRaises(MarketError):
            self.system.get_investor("I1").balance = -1

    def test_abstract_classes(self):
        for abstract in (Transaction, AnomalyDetector):
            with self.assertRaises(TypeError):
                abstract()
        with self.assertRaises(TypeError):
            Analyzer(None)

    def test_duplicates(self):
        with self.assertRaises(MarketError):
            self.system.add_investor("i1", "Other", 5)
        with self.assertRaises(MarketError):
            self.system.add_stock("abc", "Other", "Tech", 5)

    def test_buy_and_sell(self):
        self.system.record_transaction("BUY", "I1", "ABC", 100, 10, "2026-01-05")
        investor = self.system.get_investor("I1")
        self.assertEqual(investor.balance, 9000)
        self.assertEqual(investor.portfolio.get_quantity("ABC"), 100)
        self.system.record_transaction("SELL", "I1", "ABC", 40, 12, "2026-01-06")
        self.assertEqual(investor.balance, 9480)
        self.assertEqual(investor.portfolio.get_quantity("ABC"), 60)
        self.assertEqual(len(investor.get_transactions()), 2)

    def test_bad_transactions(self):
        self.system.record_transaction("BUY", "I1", "ABC", 10, 10, "2026-01-05")
        bad = [("SELL", "I1", "ABC", 11, 10, "2026-01-06"),     # not enough shares
               ("BUY", "I1", "ABC", 10000, 10, "2026-01-06"),   # not enough money
               ("BUY", "NOPE", "ABC", 1, 1, "2026-01-06"),      # missing investor
               ("BUY", "I1", "NOPE", 1, 1, "2026-01-06"),       # missing stock
               ("BUY", "I1", "ABC", -1, 1, "2026-01-06"),       # negative quantity
               ("BUY", "I1", "ABC", 1.5, 1, "2026-01-06"),      # not a whole number
               ("BUY", "I1", "ABC", 1, -1, "2026-01-06"),       # negative price
               ("BUY", "I1", "ABC", 1, 1, "06-01-2026"),        # wrong date format
               ("HOLD", "I1", "ABC", 1, 1, "2026-01-06")]       # wrong type
        for trade in bad:
            with self.assertRaises(MarketError, msg=str(trade)):
                self.system.record_transaction(*trade)
        self.assertEqual(len(self.system.list_transactions()), 1)  # nothing extra saved

    def test_search_and_sort(self):
        self.system.add_investor("I2", "Zara", 500)
        self.assertEqual(len(self.system.search_investors("zar")), 1)
        names = [i.name for i in self.system.sort_investors("name", descending=True)]
        self.assertEqual(names, ["Zara", "Ali"])
        with self.assertRaises(MarketError):
            self.system.sort_investors("colour")

    def test_delete_rules(self):
        self.system.record_transaction("BUY", "I1", "ABC", 1, 10, "2026-01-05")
        with self.assertRaises(MarketError):
            self.system.delete_investor("I1")
        with self.assertRaises(MarketError):
            self.system.delete_stock("ABC")


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        self.system = MarketSystem()
        create_sample_data(self.system)

    def test_sample_data_size(self):
        self.assertGreaterEqual(len(self.system.list_investors()), 2)
        self.assertGreaterEqual(len(self.system.list_stocks()), 3)
        self.assertGreaterEqual(len(self.system.get_market_data("HBL")), 10)
        self.assertGreaterEqual(len(self.system.list_transactions()), 10)

    def test_behavior(self):
        text = "\n".join(InvestorBehaviorAnalyzer(self.system).analyze("I001"))
        self.assertIn("Total trades : 8", text)
        self.assertIn("Most traded  : HBL", text)
        self.assertIn("Frequent trading", text)
        self.assertIn("bought HBL 3 times", text)
        calm = "\n".join(InvestorBehaviorAnalyzer(self.system).analyze("I002"))
        self.assertIn("No unusual patterns", calm)

    def test_story(self):
        text = "\n".join(StockStoryGenerator(self.system).analyze("SYS"))
        self.assertIn("Start price    : 400.00", text)
        self.assertIn("End price      : 448.00", text)
        self.assertIn("+12.00%", text)
        self.assertIn("overseas software contract", text)

    def test_detectors(self):
        hbl = self.system.get_market_data("HBL")
        self.assertEqual([a.date for a in PriceAnomalyDetector().detect(hbl)], ["2026-11-09"])
        self.assertEqual([a.date for a in VolumeAnomalyDetector().detect(hbl)], ["2026-11-09"])
        self.assertTrue(VolatilityAnomalyDetector().detect(hbl))
        luck = self.system.get_market_data("LUCK")
        self.assertTrue(any("Swing" in a.message for a in VolatilityAnomalyDetector().detect(luck)))
        self.assertEqual(find_anomalies(self.system, "SYS"), [])

    def test_trade_context(self):
        text = "\n".join(TradeContextAnalyzer(self.system).analyze("T005"))
        self.assertIn("2026-11-09", text)
        self.assertIn("Quarterly profit announced", text)

    def test_reports(self):
        self.assertIn("INVESTOR REPORT", investor_report(self.system, "I001"))
        self.assertIn("STOCK REPORT", stock_report(self.system, "HBL"))
        self.assertIn("MARKET ACTIVITY REPORT", market_report(self.system))

    def test_missing_records(self):
        with self.assertRaises(MarketError):
            InvestorBehaviorAnalyzer(self.system).analyze("NOPE")
        with self.assertRaises(MarketError):
            TradeContextAnalyzer(self.system).analyze("T999")


class StorageTests(unittest.TestCase):
    def test_save_and_load(self):
        with tempfile.TemporaryDirectory() as folder:
            storage = DataStorage(os.path.join(folder, "data.json"))
            original = MarketSystem()
            create_sample_data(original)
            storage.save(original)
            loaded = MarketSystem()
            storage.load(loaded)
            self.assertEqual(len(loaded.list_transactions()), 12)
            self.assertEqual(loaded.get_investor("I001").balance,
                             original.get_investor("I001").balance)
            self.assertEqual(len(loaded.get_investor("I001").get_transactions()), 8)
            self.assertEqual(len(loaded.get_market_data("HBL")), 12)
            self.assertEqual(len(loaded.get_events()), 4)

    def test_damaged_and_missing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "data.json")
            with self.assertRaises(MarketError):        # missing
                DataStorage(path).load(MarketSystem())
            with open(path, "w") as file:
                file.write("{ not json")
            with self.assertRaises(MarketError):        # damaged
                DataStorage(path).load(MarketSystem())
            with self.assertRaises(MarketError):        # cannot write
                DataStorage(os.path.join(folder, "nofolder", "x.json")).save(MarketSystem())


if __name__ == "__main__":
    unittest.main()
