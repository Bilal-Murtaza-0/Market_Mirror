"""
reports.py - Three formatted terminal reports (each function returns text).
"""

from analyzers import InvestorBehaviorAnalyzer, StockStoryGenerator, find_anomalies

LINE = "=" * 62


def investor_report(system, investor_id):
    investor = system.get_investor(investor_id)
    prices = system.get_prices()
    portfolio_value = investor.portfolio.total_value(prices)

    lines = [LINE, f"INVESTOR REPORT - {investor.name}", LINE,
             f"Investor ID     : {investor.investor_id}",
             f"Cash balance    : {investor.balance:,.2f}",
             f"Portfolio value : {portfolio_value:,.2f}",
             f"Net worth       : {investor.balance + portfolio_value:,.2f}",
             "", "Holdings:"]
    holdings = investor.portfolio.get_holdings()
    if holdings:
        lines.append(f"  {'Symbol':<8}{'Shares':>8}{'Price':>12}{'Value':>16}")
        for symbol, quantity in holdings.items():
            price = prices.get(symbol, 0)
            lines.append(f"  {symbol:<8}{quantity:>8}{price:>12,.2f}{quantity * price:>16,.2f}")
    else:
        lines.append("  (no shares owned)")

    lines.append("")
    lines.append("Transactions:")
    trades = investor.get_transactions()
    if trades:
        for trade in trades:
            lines.append(f"  {trade.transaction_id} {trade.date} {trade.TYPE:<4} "
                         f"{trade.symbol:<5} {trade.quantity} @ {trade.price:,.2f}")
    else:
        lines.append("  (none)")

    lines.append("")
    lines.extend(InvestorBehaviorAnalyzer(system).analyze(investor.investor_id)[2:])
    lines.append(LINE)
    return "\n".join(lines)


def stock_report(system, symbol):
    stock = system.get_stock(symbol)
    lines = [LINE, f"STOCK REPORT - {stock.symbol}", LINE,
             f"Company       : {stock.name}",
             f"Sector        : {stock.sector}",
             f"Current price : {stock.price:,.2f}", ""]
    lines.extend(StockStoryGenerator(system).analyze(stock.symbol)[2:])

    lines.append("")
    lines.append("Anomalies:")
    anomalies = find_anomalies(system, stock.symbol)
    if anomalies:
        for anomaly in anomalies:
            lines.append(f"  {anomaly}")
    else:
        lines.append("  None.")

    lines.append("")
    lines.append("Held by:")
    holders = 0
    for investor in system.list_investors():
        quantity = investor.portfolio.get_quantity(stock.symbol)
        if quantity > 0:
            lines.append(f"  {investor.name}: {quantity} shares")
            holders += 1
    if holders == 0:
        lines.append("  Nobody.")
    lines.append(LINE)
    return "\n".join(lines)


def market_report(system):
    trades = system.list_transactions()
    lines = [LINE, "MARKET ACTIVITY REPORT", LINE,
             f"Investors : {len(system.list_investors())}",
             f"Stocks    : {len(system.list_stocks())}",
             f"Trades    : {len(trades)}"]

    bought = sum(t.total_value() for t in trades if t.TYPE == "BUY")
    sold = sum(t.total_value() for t in trades if t.TYPE == "SELL")
    lines.append(f"Total bought : {bought:,.2f}")
    lines.append(f"Total sold   : {sold:,.2f}")

    if trades:
        counts = {}
        for trade in trades:
            counts[trade.symbol] = counts.get(trade.symbol, 0) + 1
        top = max(counts, key=counts.get)
        lines.append(f"Most traded stock : {top} ({counts[top]} trades)")

    lines.append("")
    lines.append("Stock performance:")
    lines.append(f"  {'Symbol':<8}{'Start':>10}{'End':>10}{'Change':>10}")
    for stock in system.list_stocks():
        records = system.get_market_data(stock.symbol)
        if records:
            start, end = records[0].close, records[-1].close
            change = (end - start) / start * 100
            lines.append(f"  {stock.symbol:<8}{start:>10,.2f}{end:>10,.2f}{change:>9.2f}%")
        else:
            lines.append(f"  {stock.symbol:<8}  no market data")

    anomalies = find_anomalies(system)
    lines.append("")
    lines.append(f"Anomalies found: {len(anomalies)}")
    for anomaly in anomalies:
        lines.append(f"  {anomaly}")

    lines.append("")
    lines.append("Market events:")
    events = system.get_events()
    if events:
        for event in events:
            lines.append(f"  {event.date} [{event.symbol}] {event.description}")
    else:
        lines.append("  (none)")
    lines.append(LINE)
    return "\n".join(lines)
