"""
manager.py - MarketSystem keeps all the records and applies the rules.

Investors and stocks are stored in dictionaries (found by ID / symbol).
Transactions, market data and events are stored in lists.
"""

from models import (BuyTransaction, Investor, MarketData, MarketError, MarketEvent,
                    SellTransaction, Stock, make_transaction)


class MarketSystem:
    def __init__(self):
        self._investors = {}     # "I001" -> Investor
        self._stocks = {}        # "HBL"  -> Stock
        self._transactions = []
        self._market_data = []
        self._events = []
        self.changed = False     # True when there is something new to save

    # ---------------- investors ----------------
    def add_investor(self, investor_id, name, balance):
        investor = Investor(investor_id, name, balance)
        if investor.investor_id in self._investors:
            raise MarketError(f"Investor ID {investor.investor_id} already exists.")
        self._investors[investor.investor_id] = investor
        self.changed = True
        return investor

    def get_investor(self, investor_id):
        key = str(investor_id).strip().upper()
        if key not in self._investors:
            raise MarketError(f"Investor '{investor_id}' was not found.")
        return self._investors[key]

    def update_investor(self, investor_id, name=None, balance=None):
        investor = self.get_investor(investor_id)
        if name is not None:
            investor.name = name
        if balance is not None:
            investor.balance = balance
        self.changed = True

    def delete_investor(self, investor_id):
        investor = self.get_investor(investor_id)
        if investor.get_transactions():
            raise MarketError("Cannot delete an investor who has transactions.")
        del self._investors[investor.investor_id]
        self.changed = True

    def list_investors(self):
        return list(self._investors.values())

    def search_investors(self, keyword):
        keyword = keyword.strip().lower()
        return [i for i in self._investors.values()
                if keyword in i.investor_id.lower() or keyword in i.name.lower()]

    def sort_investors(self, key, descending=False):
        keys = {"id": lambda i: i.investor_id,
                "name": lambda i: i.name.lower(),
                "balance": lambda i: i.balance}
        if key not in keys:
            raise MarketError("Sort investors by: id, name or balance.")
        return sorted(self._investors.values(), key=keys[key], reverse=descending)

    # ---------------- stocks ----------------
    def add_stock(self, symbol, name, sector, price):
        stock = Stock(symbol, name, sector, price)
        if stock.symbol in self._stocks:
            raise MarketError(f"Stock symbol {stock.symbol} already exists.")
        self._stocks[stock.symbol] = stock
        self.changed = True
        return stock

    def get_stock(self, symbol):
        key = str(symbol).strip().upper()
        if key not in self._stocks:
            raise MarketError(f"Stock '{symbol}' was not found.")
        return self._stocks[key]

    def has_stock(self, symbol):
        return str(symbol).strip().upper() in self._stocks

    def update_stock(self, symbol, name=None, sector=None, price=None):
        stock = self.get_stock(symbol)
        if name is not None:
            stock.name = name
        if sector is not None:
            stock.sector = sector
        if price is not None:
            stock.price = price
        self.changed = True

    def delete_stock(self, symbol):
        stock = self.get_stock(symbol)
        for transaction in self._transactions:
            if transaction.symbol == stock.symbol:
                raise MarketError("Cannot delete a stock that has transactions.")
        # its market data and events are removed together with it
        self._market_data = [m for m in self._market_data if m.symbol != stock.symbol]
        self._events = [e for e in self._events if e.symbol != stock.symbol]
        del self._stocks[stock.symbol]
        self.changed = True

    def list_stocks(self):
        return list(self._stocks.values())

    def search_stocks(self, keyword):
        keyword = keyword.strip().lower()
        return [s for s in self._stocks.values()
                if keyword in s.symbol.lower() or keyword in s.name.lower()]

    def sort_stocks(self, key, descending=False):
        keys = {"symbol": lambda s: s.symbol,
                "name": lambda s: s.name.lower(),
                "price": lambda s: s.price}
        if key not in keys:
            raise MarketError("Sort stocks by: symbol, name or price.")
        return sorted(self._stocks.values(), key=keys[key], reverse=descending)

    def get_prices(self):
        return {symbol: stock.price for symbol, stock in self._stocks.items()}

    # ---------------- market data and events ----------------
    def add_market_data(self, symbol, date, open_price, high, low, close, volume):
        """Adds one day. If that day already exists it is replaced."""
        stock = self.get_stock(symbol)
        record = MarketData(stock.symbol, date, open_price, high, low, close, volume)
        self._market_data = [m for m in self._market_data
                             if not (m.symbol == record.symbol and m.date == record.date)]
        self._market_data.append(record)
        self.changed = True

    def has_market_data(self, symbol, date):
        return self.find_market_data(symbol, date) is not None

    def find_market_data(self, symbol, date):
        for record in self._market_data:
            if record.symbol == symbol.upper() and record.date == date:
                return record
        return None

    def get_market_data(self, symbol):
        """All days of one stock, oldest first."""
        records = [m for m in self._market_data if m.symbol == symbol.strip().upper()]
        return sorted(records, key=lambda m: m.date)

    def add_event(self, date, symbol, description):
        stock = self.get_stock(symbol)
        self._events.append(MarketEvent(date, stock.symbol, description))
        self.changed = True

    def get_events(self, symbol=None, date=None):
        found = []
        for event in self._events:
            if symbol is not None and event.symbol != symbol.strip().upper():
                continue
            if date is not None and event.date != date:
                continue
            found.append(event)
        return sorted(found, key=lambda e: e.date)

    # ---------------- transactions ----------------
    def record_transaction(self, kind, investor_id, symbol, quantity, price, date):
        investor = self.get_investor(investor_id)   # investor must exist
        stock = self.get_stock(symbol)              # stock must exist
        transaction_id = f"T{len(self._transactions) + 1:03d}"
        kind = kind.strip().upper()
        if kind == "BUY":
            transaction = BuyTransaction(transaction_id, investor.investor_id,
                                         stock.symbol, quantity, price, date)
        elif kind == "SELL":
            transaction = SellTransaction(transaction_id, investor.investor_id,
                                          stock.symbol, quantity, price, date)
        else:
            raise MarketError("Transaction type must be BUY or SELL.")
        transaction.execute(investor)   # POLYMORPHISM: Buy or Sell runs here
        investor.add_transaction(transaction)
        self._transactions.append(transaction)
        self.changed = True
        return transaction

    def get_transaction(self, transaction_id):
        key = str(transaction_id).strip().upper()
        for transaction in self._transactions:
            if transaction.transaction_id == key:
                return transaction
        raise MarketError(f"Transaction '{transaction_id}' was not found.")

    def list_transactions(self, investor_id=None):
        if investor_id is None:
            return list(self._transactions)
        return self.get_investor(investor_id).get_transactions()

    def sort_transactions(self, key, descending=False):
        keys = {"date": lambda t: t.date,
                "amount": lambda t: t.total_value(),
                "symbol": lambda t: t.symbol}
        if key not in keys:
            raise MarketError("Sort transactions by: date, amount or symbol.")
        return sorted(self._transactions, key=keys[key], reverse=descending)

    # ---------------- saving and loading ----------------
    def export_data(self):
        return {
            "investors": [i.to_dict() for i in self._investors.values()],
            "stocks": [s.to_dict() for s in self._stocks.values()],
            "transactions": [t.to_dict() for t in self._transactions],
            "market_data": [m.to_dict() for m in self._market_data],
            "events": [e.to_dict() for e in self._events],
        }

    def import_data(self, data):
        # build everything first; only replace the old data if all of it is valid
        investors = {}
        for item in data["investors"]:
            investor = Investor(**item)
            investors[investor.investor_id] = investor
        stocks = {}
        for item in data["stocks"]:
            stock = Stock(**item)
            stocks[stock.symbol] = stock
        transactions = [make_transaction(item) for item in data["transactions"]]
        market_data = [MarketData(**item) for item in data["market_data"]]
        events = [MarketEvent(**item) for item in data["events"]]
        for transaction in transactions:
            if transaction.investor_id not in investors:
                raise MarketError(f"Transaction {transaction.transaction_id} has no investor.")
            investors[transaction.investor_id].add_transaction(transaction)
        self._investors, self._stocks = investors, stocks
        self._transactions, self._market_data, self._events = transactions, market_data, events
        self.changed = False

    def clear(self):
        self._investors, self._stocks = {}, {}
        self._transactions, self._market_data, self._events = [], [], []
        self.changed = True
