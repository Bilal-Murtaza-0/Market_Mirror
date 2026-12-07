"""
models.py - The main classes of MarketMirror.

OOP concepts in this file:
  Encapsulation : Investor, Portfolio and Stock keep data private (_balance,
                  _holdings, _price) and change it only through methods or
                  properties that check the value first.
  Inheritance   : BuyTransaction and SellTransaction inherit from Transaction.
  Abstraction   : Transaction is an abstract class with an abstract execute().
  Polymorphism  : Buy and Sell each write their own execute().
"""

from abc import ABC, abstractmethod
from datetime import datetime

DATE_FORMAT = "%Y-%m-%d"


class MarketError(Exception):
    """One error type for every problem (bad input, missing record, ...)."""


# ---------- small checking functions ----------
def check_text(value, name):
    text = str(value).strip()
    if text == "":
        raise MarketError(f"{name} cannot be empty.")
    return text


def check_date(value):
    try:
        return datetime.strptime(str(value).strip(), DATE_FORMAT).strftime(DATE_FORMAT)
    except ValueError:
        raise MarketError("Invalid date. Please use the format YYYY-MM-DD.")


def check_positive(value, name):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise MarketError(f"{name} must be a number.")
    if not 0 < number < float("inf"):
        raise MarketError(f"{name} must be greater than zero.")
    return number


def check_quantity(value, name="Quantity"):
    number = check_positive(value, name)
    if number != int(number):
        raise MarketError(f"{name} must be a whole number.")
    return int(number)


# ---------- Portfolio ----------
class Portfolio:
    """How many shares of each stock an investor owns."""

    def __init__(self, holdings=None):
        self._holdings = dict(holdings or {})  # protected: {"HBL": 500}

    def get_quantity(self, symbol):
        return self._holdings.get(symbol, 0)

    def add_shares(self, symbol, quantity):
        self._holdings[symbol] = self.get_quantity(symbol) + quantity

    def remove_shares(self, symbol, quantity):
        owned = self.get_quantity(symbol)
        if quantity > owned:
            raise MarketError(
                f"Not enough shares of {symbol}: you own {owned}, tried to sell {quantity}.")
        if quantity == owned:
            del self._holdings[symbol]
        else:
            self._holdings[symbol] = owned - quantity

    def get_holdings(self):
        return dict(self._holdings)  # a copy, so outside code cannot change it

    def total_value(self, prices):
        total = 0
        for symbol, quantity in self._holdings.items():
            total += quantity * prices.get(symbol, 0)
        return total


# ---------- Investor ----------
class Investor:
    def __init__(self, investor_id, name, balance=0, holdings=None):
        self._investor_id = check_text(investor_id, "Investor ID").upper()
        self._name = check_text(name, "Name")
        self._balance = 0
        self.balance = balance  # uses the setter below, so it is checked
        self._portfolio = Portfolio(holdings)
        self._transactions = []

    # getters and setters (with validation)
    @property
    def investor_id(self):
        return self._investor_id  # no setter: the ID cannot be changed

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = check_text(value, "Name")

    @property
    def balance(self):
        return self._balance

    @balance.setter
    def balance(self, value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise MarketError("Balance must be a number.")
        if not number >= 0:
            raise MarketError("Balance cannot be negative.")
        self._balance = number

    @property
    def portfolio(self):
        return self._portfolio

    def deposit(self, amount):
        self._balance += amount

    def withdraw(self, amount):
        if amount > self._balance:
            raise MarketError(
                f"Not enough balance. Needed {amount:,.2f}, available {self._balance:,.2f}.")
        self._balance -= amount

    def add_transaction(self, transaction):
        self._transactions.append(transaction)

    def get_transactions(self):
        return list(self._transactions)

    def to_dict(self):
        return {"investor_id": self._investor_id, "name": self._name,
                "balance": self._balance, "holdings": self._portfolio.get_holdings()}


# ---------- Stock ----------
class Stock:
    def __init__(self, symbol, name, sector, price):
        self._symbol = check_text(symbol, "Symbol").upper()
        self._name = check_text(name, "Company name")
        self._sector = check_text(sector, "Sector")
        self._price = check_positive(price, "Price")

    @property
    def symbol(self):
        return self._symbol

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = check_text(value, "Company name")

    @property
    def sector(self):
        return self._sector

    @sector.setter
    def sector(self, value):
        self._sector = check_text(value, "Sector")

    @property
    def price(self):
        return self._price

    @price.setter
    def price(self, value):
        self._price = check_positive(value, "Price")

    def to_dict(self):
        return {"symbol": self._symbol, "name": self._name,
                "sector": self._sector, "price": self._price}


# ---------- MarketData and MarketEvent ----------
class MarketData:
    """One trading day of one stock: prices and volume."""

    def __init__(self, symbol, date, open_price, high, low, close, volume):
        self.symbol = check_text(symbol, "Symbol").upper()
        self.date = check_date(date)
        self.open_price = check_positive(open_price, "Open price")
        self.high = check_positive(high, "High price")
        self.low = check_positive(low, "Low price")
        self.close = check_positive(close, "Close price")
        try:
            self.volume = int(volume)
        except (TypeError, ValueError):
            raise MarketError("Volume must be a whole number.")
        if self.volume < 0:
            raise MarketError("Volume cannot be negative.")
        if self.high < self.low:
            raise MarketError("High price cannot be lower than low price.")
        if not (self.low <= self.open_price <= self.high and self.low <= self.close <= self.high):
            raise MarketError("Open and close must be between the low and high price.")

    def range_percent(self):
        """Gap between the day's high and low, as % of the low."""
        return (self.high - self.low) / self.low * 100

    def to_dict(self):
        return {"symbol": self.symbol, "date": self.date, "open_price": self.open_price,
                "high": self.high, "low": self.low, "close": self.close,
                "volume": self.volume}


class MarketEvent:
    def __init__(self, date, symbol, description):
        self.date = check_date(date)
        self.symbol = check_text(symbol, "Symbol").upper()
        self.description = check_text(description, "Event description")

    def to_dict(self):
        return {"date": self.date, "symbol": self.symbol, "description": self.description}


# ---------- Transactions ----------
class Transaction(ABC):
    """ABSTRACTION: you cannot create a plain Transaction, only Buy or Sell."""

    TYPE = ""

    def __init__(self, transaction_id, investor_id, symbol, quantity, price, date):
        self.transaction_id = check_text(transaction_id, "Transaction ID").upper()
        self.investor_id = check_text(investor_id, "Investor ID").upper()
        self.symbol = check_text(symbol, "Symbol").upper()
        self.quantity = check_quantity(quantity)
        self.price = check_positive(price, "Price")
        self.date = check_date(date)

    def total_value(self):
        return self.quantity * self.price

    @abstractmethod
    def execute(self, investor):
        """Change the investor's balance and shares."""

    def to_dict(self):
        return {"type": self.TYPE, "transaction_id": self.transaction_id,
                "investor_id": self.investor_id, "symbol": self.symbol,
                "quantity": self.quantity, "price": self.price, "date": self.date}


class BuyTransaction(Transaction):  # INHERITANCE
    TYPE = "BUY"

    def execute(self, investor):  # POLYMORPHISM
        investor.withdraw(self.total_value())
        investor.portfolio.add_shares(self.symbol, self.quantity)


class SellTransaction(Transaction):  # INHERITANCE
    TYPE = "SELL"

    def execute(self, investor):  # POLYMORPHISM
        investor.portfolio.remove_shares(self.symbol, self.quantity)
        investor.deposit(self.total_value())


def make_transaction(data):
    """Builds a Buy or Sell object from saved data."""
    if data["type"] == "BUY":
        kind = BuyTransaction
    elif data["type"] == "SELL":
        kind = SellTransaction
    else:
        raise MarketError(f"Unknown transaction type: {data['type']}")
    return kind(data["transaction_id"], data["investor_id"], data["symbol"],
                data["quantity"], data["price"], data["date"])
