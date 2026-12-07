"""
analyzers.py - The four analysis modules.

OOP concepts in this file:
  Abstraction   : Analyzer and AnomalyDetector are abstract classes (ABC).
  Inheritance   : every analyzer / detector inherits from one of them.
  Polymorphism  : each subclass writes its own analyze() / detect(), so the
                  same call gives a different result for each object.

analyze() returns a list of text lines. detect() returns a list of Anomaly.
"""

import statistics
from abc import ABC, abstractmethod
from datetime import datetime

from models import DATE_FORMAT


def percent_change(old, new):
    return (new - old) / old * 100


# ---------- abstract base classes ----------
class Analyzer(ABC):
    def __init__(self, system):
        self.system = system

    @abstractmethod
    def analyze(self, target):
        """Return a list of text lines."""


class AnomalyDetector(ABC):
    @abstractmethod
    def detect(self, records):
        """records = the MarketData days of ONE stock, oldest first."""


class Anomaly:
    def __init__(self, symbol, date, kind, message):
        self.symbol = symbol
        self.date = date
        self.kind = kind
        self.message = message

    def __str__(self):
        return f"{self.date} | {self.symbol:<5} | {self.kind:<10} | {self.message}"


# ---------- 1. Investor Behavior Analyzer ----------
class InvestorBehaviorAnalyzer(Analyzer):
    FREQUENT_TRADES = 4    # this many trades ...
    WITHIN_DAYS = 7        # ... inside this many days = frequent trading
    REPEAT_COUNT = 3       # same action on the same stock this many times = repeated

    def analyze(self, investor_id):
        investor = self.system.get_investor(investor_id)
        trades = investor.get_transactions()
        lines = [f"Investor Behavior: {investor.name} ({investor.investor_id})", "-" * 60]
        if not trades:
            lines.append("This investor has no trades yet.")
            return lines

        buys = [t for t in trades if t.TYPE == "BUY"]
        sells = [t for t in trades if t.TYPE == "SELL"]
        counts = {}
        for trade in trades:
            counts[trade.symbol] = counts.get(trade.symbol, 0) + 1
        most_traded = max(counts, key=counts.get)
        lines.append(f"Total trades : {len(trades)}")
        lines.append(f"Buy trades   : {len(buys)}")
        lines.append(f"Sell trades  : {len(sells)}")
        lines.append(f"Most traded  : {most_traded} ({counts[most_traded]} trades)")

        flags = []
        # Rule 1: 4 trades inside 7 days
        dates = sorted(datetime.strptime(t.date, DATE_FORMAT) for t in trades)
        last = self.FREQUENT_TRADES - 1
        for i in range(len(dates) - last):
            if (dates[i + last] - dates[i]).days <= self.WITHIN_DAYS:
                flags.append(f"Frequent trading: {self.FREQUENT_TRADES} trades within "
                             f"{self.WITHIN_DAYS} days (from {dates[i].strftime(DATE_FORMAT)})")
                break
        # Rule 2: same stock bought (or sold) 3 or more times
        for word, group in (("bought", buys), ("sold", sells)):
            per_stock = {}
            for trade in group:
                per_stock[trade.symbol] = per_stock.get(trade.symbol, 0) + 1
            for symbol, count in per_stock.items():
                if count >= self.REPEAT_COUNT:
                    flags.append(f"Repeated behavior: {word} {symbol} {count} times")

        lines.append("")
        lines.append("Pattern flags:")
        if flags:
            for flag in flags:
                lines.append(f"  [!] {flag}")
        else:
            lines.append("  No unusual patterns found.")
        return lines


# ---------- 2. Stock Story Generator ----------
class StockStoryGenerator(Analyzer):
    def analyze(self, symbol):
        stock = self.system.get_stock(symbol)
        records = self.system.get_market_data(stock.symbol)
        lines = [f"Stock Story: {stock.symbol} - {stock.name}", "-" * 60]
        if not records:
            lines.append("No market data for this stock.")
            return lines

        start = records[0].close
        end = records[-1].close
        change = percent_change(start, end)
        highest = max(r.high for r in records)
        lowest = min(r.low for r in records)
        average_volume = statistics.mean(r.volume for r in records)

        lines.append(f"Period         : {records[0].date} to {records[-1].date} "
                     f"({len(records)} days)")
        lines.append(f"Start price    : {start:,.2f}")
        lines.append(f"End price      : {end:,.2f}")
        lines.append(f"Change         : {change:+.2f}%")
        lines.append(f"Highest price  : {highest:,.2f}")
        lines.append(f"Lowest price   : {lowest:,.2f}")
        lines.append(f"Average volume : {average_volume:,.0f}")
        lines.append("")
        lines.append("Market events:")
        events = self.system.get_events(stock.symbol)
        if events:
            for event in events:
                lines.append(f"  {event.date}: {event.description}")
        else:
            lines.append("  None recorded.")
        return lines


# ---------- 3. Market Anomaly Detector (three small detectors) ----------
class PriceAnomalyDetector(AnomalyDetector):
    LIMIT = 5   # percent

    def detect(self, records):
        found = []
        for i in range(1, len(records)):
            change = percent_change(records[i - 1].close, records[i].close)
            if abs(change) > self.LIMIT:
                found.append(Anomaly(records[i].symbol, records[i].date, "Price",
                                     f"Price moved {change:+.2f}% in one day"))
        return found


class VolumeAnomalyDetector(AnomalyDetector):
    TIMES = 2   # more than 2x the average volume

    def detect(self, records):
        if not records:
            return []
        average = statistics.mean(r.volume for r in records)
        found = []
        for record in records:
            if record.volume > self.TIMES * average:
                found.append(Anomaly(record.symbol, record.date, "Volume",
                                     f"Volume {record.volume:,} is "
                                     f"{record.volume / average:.1f}x the average"))
        return found


class VolatilityAnomalyDetector(AnomalyDetector):
    RANGE_LIMIT = 6   # high/low gap in one day (percent)
    SWING_LIMIT = 3   # two moves in a row, in opposite directions (percent)

    def detect(self, records):
        found = []
        for record in records:
            if record.range_percent() > self.RANGE_LIMIT:
                found.append(Anomaly(record.symbol, record.date, "Volatility",
                                     f"High/low gap is {record.range_percent():.1f}%"))
        for i in range(2, len(records)):
            first = percent_change(records[i - 2].close, records[i - 1].close)
            second = percent_change(records[i - 1].close, records[i].close)
            if abs(first) > self.SWING_LIMIT and abs(second) > self.SWING_LIMIT \
                    and first * second < 0:
                found.append(Anomaly(records[i].symbol, records[i].date, "Volatility",
                                     f"Swing: {first:+.1f}% then {second:+.1f}%"))
        return found


ALL_DETECTORS = [PriceAnomalyDetector(), VolumeAnomalyDetector(), VolatilityAnomalyDetector()]


def find_anomalies(system, symbol=None):
    """Runs every detector on one stock (or on all stocks if symbol is None)."""
    if symbol is None:
        symbols = [stock.symbol for stock in system.list_stocks()]
    else:
        symbols = [system.get_stock(symbol).symbol]
    found = []
    for sym in symbols:
        records = system.get_market_data(sym)
        for detector in ALL_DETECTORS:          # POLYMORPHISM: same call, 3 behaviors
            found.extend(detector.detect(records))
    return sorted(found, key=lambda a: a.date)


# ---------- 4. Trade Context Analyzer ----------
class TradeContextAnalyzer(Analyzer):
    def analyze(self, transaction_id):
        trade = self.system.get_transaction(transaction_id)
        investor = self.system.get_investor(trade.investor_id)
        lines = [f"Trade Context: {trade.transaction_id}", "-" * 60,
                 f"{investor.name} {trade.TYPE} {trade.quantity} x {trade.symbol} "
                 f"at {trade.price:,.2f} on {trade.date}", ""]

        day = self.system.find_market_data(trade.symbol, trade.date)
        if day is None:
            lines.append("No market data for this stock on that date.")
        else:
            records = self.system.get_market_data(trade.symbol)
            average = statistics.mean(r.volume for r in records)
            lines.append(f"Market on {trade.date}:")
            lines.append(f"  Open {day.open_price:,.2f} | High {day.high:,.2f} | "
                         f"Low {day.low:,.2f} | Close {day.close:,.2f}")
            lines.append(f"  Volume {day.volume:,} ({day.volume / average:.1f}x the average)")
            if day.low <= trade.price <= day.high:
                lines.append("  The trade price was inside the day's range.")
            else:
                lines.append("  The trade price was OUTSIDE the day's range.")

        lines.append("")
        lines.append("Market events on this date:")
        events = self.system.get_events(trade.symbol, trade.date)
        if events:
            for event in events:
                lines.append(f"  {event.description}")
        else:
            lines.append("  None recorded.")
        return lines
