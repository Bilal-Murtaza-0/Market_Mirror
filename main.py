"""
main.py - Menu-driven terminal program.  Run it with:  python main.py

Safe input: the read_... functions keep asking until the user types a valid
value. Every menu action runs inside run(), which catches errors and prints a
message instead of crashing.
"""

from analyzers import (InvestorBehaviorAnalyzer, StockStoryGenerator, TradeContextAnalyzer,
                       find_anomalies)
from manager import MarketSystem
from models import MarketError, check_date
from reports import investor_report, market_report, stock_report
from sample_data import create_sample_data
from storage import DataStorage

STORAGE = DataStorage()


# ---------------------------------------------------------------
# Safe input
# ---------------------------------------------------------------
def read_text(prompt, blank_ok=False):
    while True:
        text = input(prompt).strip()
        if text or blank_ok:
            return text
        print("  This cannot be empty. Try again.")


def read_number(prompt, blank_ok=False):
    while True:
        text = input(prompt).strip().replace(",", "")
        if text == "" and blank_ok:
            return None
        try:
            return float(text)
        except ValueError:
            print("  Please type a number, for example 150.5")


def read_whole(prompt):
    while True:
        text = input(prompt).strip().replace(",", "")
        try:
            return int(text)
        except ValueError:
            print("  Please type a whole number, for example 100")


def read_date(prompt):
    while True:
        try:
            return check_date(input(prompt))
        except MarketError as problem:
            print(f"  {problem}")


def read_choice(prompt, options):
    while True:
        text = input(prompt).strip().lower()
        if text in options:
            return text
        print(f"  Please choose one of: {', '.join(options)}")


def yes(question):
    return input(question + " (y/n): ").strip().lower() == "y"


# ---------------------------------------------------------------
# Printing helpers
# ---------------------------------------------------------------
def print_investors(system, investors):
    if not investors:
        print("  Nothing found.")
        return
    prices = system.get_prices()
    print(f"  {'ID':<8}{'Name':<22}{'Balance':>16}{'Shares value':>16}")
    for i in investors:
        print(f"  {i.investor_id:<8}{i.name:<22}{i.balance:>16,.2f}"
              f"{i.portfolio.total_value(prices):>16,.2f}")


def print_stocks(stocks):
    if not stocks:
        print("  Nothing found.")
        return
    print(f"  {'Symbol':<8}{'Company':<26}{'Sector':<14}{'Price':>12}")
    for s in stocks:
        print(f"  {s.symbol:<8}{s.name:<26}{s.sector:<14}{s.price:>12,.2f}")


def print_transactions(transactions):
    if not transactions:
        print("  Nothing found.")
        return
    print(f"  {'ID':<6}{'Date':<12}{'Investor':<10}{'Type':<6}{'Symbol':<8}"
          f"{'Qty':>7}{'Price':>12}{'Total':>16}")
    for t in transactions:
        print(f"  {t.transaction_id:<6}{t.date:<12}{t.investor_id:<10}{t.TYPE:<6}{t.symbol:<8}"
              f"{t.quantity:>7}{t.price:>12,.2f}{t.total_value():>16,.2f}")


def print_lines(lines):
    print()
    for line in lines:
        print(line)


# ---------------------------------------------------------------
# Running actions safely + saving
# ---------------------------------------------------------------
def save_if_changed(system):
    if system.changed:
        try:
            STORAGE.save(system)
            system.changed = False
        except MarketError as problem:
            print(f"Warning: {problem}")


def run(action, system):
    try:
        action(system)
    except MarketError as problem:
        print(f"Error: {problem}")
    except Exception as problem:  # safety net so the program never crashes
        print(f"Unexpected problem: {problem}")
    save_if_changed(system)


def show_menu(title, items):
    print(f"\n--- {title} ---")
    for number, text in enumerate(items, start=1):
        print(f"  {number}. {text}")
    print("  0. Back")
    return input("Your choice: ").strip()


# ---------------------------------------------------------------
# Investors
# ---------------------------------------------------------------
def add_investor(system):
    investor_id = read_text("Investor ID (example I003): ")
    name = read_text("Name: ")
    balance = read_number("Starting balance: ")
    investor = system.add_investor(investor_id, name, balance)
    print(f"Investor {investor.investor_id} added.")


def view_investors(system):
    print_investors(system, system.list_investors())


def update_investor(system):
    investor = system.get_investor(read_text("Investor ID to update: "))
    name = read_text("New name (press Enter to keep): ", blank_ok=True)
    balance = read_number("New balance (press Enter to keep): ", blank_ok=True)
    system.update_investor(investor.investor_id, name or None, balance)
    print("Investor updated.")


def delete_investor(system):
    investor = system.get_investor(read_text("Investor ID to delete: "))
    if yes(f"Delete {investor.name}?"):
        system.delete_investor(investor.investor_id)
        print("Investor deleted.")


def search_investors(system):
    print_investors(system, system.search_investors(read_text("Search (ID or name): ")))


def sort_investors(system):
    key = read_choice("Sort by (id / name / balance): ", ["id", "name", "balance"])
    order = read_choice("Order (asc / desc): ", ["asc", "desc"])
    print_investors(system, system.sort_investors(key, order == "desc"))


def investor_menu(system):
    items = ["Add investor", "View all investors", "Update investor", "Delete investor",
             "Search investors", "Sort investors"]
    while True:
        choice = show_menu("Investor Management", items)
        if choice == "0":
            return
        elif choice == "1":
            run(add_investor, system)
        elif choice == "2":
            run(view_investors, system)
        elif choice == "3":
            run(update_investor, system)
        elif choice == "4":
            run(delete_investor, system)
        elif choice == "5":
            run(search_investors, system)
        elif choice == "6":
            run(sort_investors, system)
        else:
            print("Invalid choice. Please type one of the numbers in the menu.")


# ---------------------------------------------------------------
# Stocks
# ---------------------------------------------------------------
def add_stock(system):
    symbol = read_text("Symbol (example OGDC): ")
    name = read_text("Company name: ")
    sector = read_text("Sector: ")
    price = read_number("Current price: ")
    stock = system.add_stock(symbol, name, sector, price)
    print(f"Stock {stock.symbol} added.")


def view_stocks(system):
    print_stocks(system.list_stocks())


def update_stock(system):
    stock = system.get_stock(read_text("Stock symbol to update: "))
    name = read_text("New company name (Enter to keep): ", blank_ok=True)
    sector = read_text("New sector (Enter to keep): ", blank_ok=True)
    price = read_number("New price (Enter to keep): ", blank_ok=True)
    system.update_stock(stock.symbol, name or None, sector or None, price)
    print("Stock updated.")


def delete_stock(system):
    stock = system.get_stock(read_text("Stock symbol to delete: "))
    if yes(f"Delete {stock.symbol} and its market data?"):
        system.delete_stock(stock.symbol)
        print("Stock deleted.")


def search_stocks(system):
    print_stocks(system.search_stocks(read_text("Search (symbol or company): ")))


def sort_stocks(system):
    key = read_choice("Sort by (symbol / name / price): ", ["symbol", "name", "price"])
    order = read_choice("Order (asc / desc): ", ["asc", "desc"])
    print_stocks(system.sort_stocks(key, order == "desc"))


def stock_menu(system):
    items = ["Add stock", "View all stocks", "Update stock", "Delete stock",
             "Search stocks", "Sort stocks"]
    while True:
        choice = show_menu("Stock Management", items)
        if choice == "0":
            return
        elif choice == "1":
            run(add_stock, system)
        elif choice == "2":
            run(view_stocks, system)
        elif choice == "3":
            run(update_stock, system)
        elif choice == "4":
            run(delete_stock, system)
        elif choice == "5":
            run(search_stocks, system)
        elif choice == "6":
            run(sort_stocks, system)
        else:
            print("Invalid choice. Please type one of the numbers in the menu.")


# ---------------------------------------------------------------
# Transactions
# ---------------------------------------------------------------
def make_trade(system, kind):
    investor_id = read_text("Investor ID: ")
    symbol = read_text("Stock symbol: ")
    quantity = read_number("Quantity (shares): ")
    price = read_number("Price per share: ")
    date = read_date("Date (YYYY-MM-DD): ")
    trade = system.record_transaction(kind, investor_id, symbol, quantity, price, date)
    investor = system.get_investor(investor_id)
    print(f"Recorded {trade.transaction_id}: {trade.TYPE} {trade.quantity} x {trade.symbol}")
    print(f"New balance: {investor.balance:,.2f} | "
          f"{trade.symbol} shares owned: {investor.portfolio.get_quantity(trade.symbol)}")


def buy(system):
    make_trade(system, "BUY")


def sell(system):
    make_trade(system, "SELL")


def view_transactions(system):
    print_transactions(system.list_transactions())


def view_investor_transactions(system):
    print_transactions(system.list_transactions(read_text("Investor ID: ")))


def sort_transactions(system):
    key = read_choice("Sort by (date / amount / symbol): ", ["date", "amount", "symbol"])
    order = read_choice("Order (asc / desc): ", ["asc", "desc"])
    print_transactions(system.sort_transactions(key, order == "desc"))


def transaction_menu(system):
    items = ["Record BUY", "Record SELL", "View all transactions",
             "View one investor's transactions", "Sort transactions"]
    while True:
        choice = show_menu("Transactions", items)
        if choice == "0":
            return
        elif choice == "1":
            run(buy, system)
        elif choice == "2":
            run(sell, system)
        elif choice == "3":
            run(view_transactions, system)
        elif choice == "4":
            run(view_investor_transactions, system)
        elif choice == "5":
            run(sort_transactions, system)
        else:
            print("Invalid choice. Please type one of the numbers in the menu.")


# ---------------------------------------------------------------
# Market data and events
# ---------------------------------------------------------------
def add_market_data(system):
    symbol = read_text("Stock symbol: ")
    date = read_date("Date (YYYY-MM-DD): ")
    open_price = read_number("Open price: ")
    high = read_number("High price: ")
    low = read_number("Low price: ")
    close = read_number("Close price: ")
    volume = read_whole("Volume: ")
    system.add_market_data(symbol, date, open_price, high, low, close, volume)
    print("Market data saved.")


def view_market_data(system):
    stock = system.get_stock(read_text("Stock symbol: "))
    records = system.get_market_data(stock.symbol)
    if not records:
        print("  No market data for this stock.")
        return
    print(f"  {'Date':<12}{'Open':>10}{'High':>10}{'Low':>10}{'Close':>10}{'Volume':>12}")
    for r in records:
        print(f"  {r.date:<12}{r.open_price:>10,.2f}{r.high:>10,.2f}{r.low:>10,.2f}"
              f"{r.close:>10,.2f}{r.volume:>12,}")


def add_event(system):
    symbol = read_text("Stock symbol: ")
    date = read_date("Event date (YYYY-MM-DD): ")
    description = read_text("What happened: ")
    system.add_event(date, symbol, description)
    print("Event added.")


def view_events(system):
    symbol = read_text("Stock symbol (Enter = all): ", blank_ok=True)
    if symbol:
        system.get_stock(symbol)  # error if the stock does not exist
    events = system.get_events(symbol or None)
    if not events:
        print("  No events found.")
    for event in events:
        print(f"  {event.date} [{event.symbol}] {event.description}")


def market_menu(system):
    items = ["Add daily market data", "View market data of a stock",
             "Add market event", "View market events"]
    while True:
        choice = show_menu("Market Data and Events", items)
        if choice == "0":
            return
        elif choice == "1":
            run(add_market_data, system)
        elif choice == "2":
            run(view_market_data, system)
        elif choice == "3":
            run(add_event, system)
        elif choice == "4":
            run(view_events, system)
        else:
            print("Invalid choice. Please type one of the numbers in the menu.")


# ---------------------------------------------------------------
# Analysis and reports
# ---------------------------------------------------------------
def run_behavior(system):
    print_lines(InvestorBehaviorAnalyzer(system).analyze(read_text("Investor ID: ")))


def run_story(system):
    print_lines(StockStoryGenerator(system).analyze(read_text("Stock symbol: ")))


def run_anomalies(system):
    symbol = read_text("Stock symbol (Enter = all stocks): ", blank_ok=True)
    found = find_anomalies(system, symbol or None)
    print(f"\nAnomalies found: {len(found)}")
    for anomaly in found:
        print(f"  {anomaly}")


def run_context(system):
    print_transactions(system.list_transactions())
    print_lines(TradeContextAnalyzer(system).analyze(read_text("Transaction ID: ")))


def run_polymorphism_demo(system):
    """Same method name analyze() - a different result for each object."""
    investors, stocks = system.list_investors(), system.list_stocks()
    trades = system.list_transactions()
    if not (investors and stocks and trades):
        print("Need at least one investor, stock and transaction.")
        return
    pairs = [(InvestorBehaviorAnalyzer(system), investors[0].investor_id),
             (StockStoryGenerator(system), stocks[0].symbol),
             (TradeContextAnalyzer(system), trades[0].transaction_id)]
    for analyzer, target in pairs:
        print(f"\n>>> {type(analyzer).__name__}.analyze('{target}')")
        print_lines(analyzer.analyze(target))


def show_irregularities(system):
    found = find_anomalies(system)
    if not found:
        print("No irregularities found.")
        return
    per_stock = {}
    for anomaly in found:
        per_stock.setdefault(anomaly.symbol, []).append(anomaly)
    print(f"\nIrregularities found: {len(found)}")
    print(f"  {'Symbol':<8}{'Price':>7}{'Volume':>8}{'Volatility':>12}{'Latest date':>14}")
    for symbol, items in per_stock.items():
        counts = [len([a for a in items if a.kind == kind])
                  for kind in ("Price", "Volume", "Volatility")]
        latest = max(a.date for a in items)
        print(f"  {symbol:<8}{counts[0]:>7}{counts[1]:>8}{counts[2]:>12}{latest:>14}")
    print("\nMost recent 10:")
    for anomaly in sorted(found, key=lambda a: a.date, reverse=True)[:10]:
        print(f"  {anomaly}")


def analysis_menu(system):
    items = ["Investor Behavior Analyzer", "Stock Story Generator", "Market Anomaly Detector",
             "Trade Context Analyzer", "Polymorphism demo", "Irregularity summary (which stock, when)"]
    while True:
        choice = show_menu("Analysis Modules", items)
        if choice == "0":
            return
        elif choice == "1":
            run(run_behavior, system)
        elif choice == "2":
            run(run_story, system)
        elif choice == "3":
            run(run_anomalies, system)
        elif choice == "4":
            run(run_context, system)
        elif choice == "5":
            run(run_polymorphism_demo, system)
        elif choice == "6":
            run(show_irregularities, system)
        else:
            print("Invalid choice. Please type one of the numbers in the menu.")


def investor_report_action(system):
    print(investor_report(system, read_text("Investor ID: ")))


def stock_report_action(system):
    print(stock_report(system, read_text("Stock symbol: ")))


def market_report_action(system):
    print(market_report(system))


def report_menu(system):
    items = ["Investor report", "Stock report", "Market activity report"]
    while True:
        choice = show_menu("Reports", items)
        if choice == "0":
            return
        elif choice == "1":
            run(investor_report_action, system)
        elif choice == "2":
            run(stock_report_action, system)
        elif choice == "3":
            run(market_report_action, system)
        else:
            print("Invalid choice. Please type one of the numbers in the menu.")


# ---------------------------------------------------------------
# Start-up and main menu
# ---------------------------------------------------------------
def start():
    system = MarketSystem()
    if STORAGE.exists():
        try:
            STORAGE.load(system)
            print("Saved data loaded.")
            return system
        except MarketError as problem:
            print(f"Warning: {problem} Starting with sample data instead.")
            system = MarketSystem()
    create_sample_data(system)
    print("Sample data created (2 investors, 3 stocks, 12 days of prices).")
    save_if_changed(system)
    return system


def main():
    system = start()
    items = ["Investor Management", "Stock Management", "Transactions",
             "Market Data and Events", "Analysis Modules", "Reports", "Save now"]
    try:
        while True:
            print("\n" + "=" * 46)
            print("   MarketMirror - Stock Market Analysis")
            print("=" * 46)
            for number, text in enumerate(items, start=1):
                print(f"  {number}. {text}")
            print("  0. Exit")
            choice = input("Your choice: ").strip()
            if choice == "0":
                break
            elif choice == "1":
                investor_menu(system)
            elif choice == "2":
                stock_menu(system)
            elif choice == "3":
                transaction_menu(system)
            elif choice == "4":
                market_menu(system)
            elif choice == "5":
                analysis_menu(system)
            elif choice == "6":
                report_menu(system)
            elif choice == "7":
                system.changed = True
                save_if_changed(system)
                print("Data saved.")
            else:
                print("Invalid choice. Please type one of the numbers in the menu.")
    except (KeyboardInterrupt, EOFError):
        print()
    system.changed = True
    save_if_changed(system)
    print("Goodbye!")


if __name__ == "__main__":
    main()
