"""
sample_data.py - Creates realistic (but fictional) demo data.

2 investors, 3 stocks, 12 days of market data per stock, 4 market events
and 12 transactions. Prices are made up for testing only (Rs.).
The data is built so every analyzer has something to show:
  HBL  -> price anomaly, volume anomaly, volatility anomaly
  LUCK -> consecutive-swing volatility and volume anomaly
  SYS  -> calm, steady stock (no anomalies)
  Ali  -> frequent trading, repeated buying, quick flip
  Sara -> normal behavior
"""

DATES = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06",
         "2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13",
         "2026-11-16", "2026-11-17"]

# symbol: (company, sector, closing prices, volumes, indexes of extra-wide days)
STOCK_SERIES = {
    "HBL": ("Habib Bank Limited", "Banking",
            [150, 151.5, 152, 150.8, 153, 161.5, 160, 158.5, 159, 157, 158, 160],
            [1000000, 1100000, 900000, 1000000, 1200000, 3100000,
             1300000, 1000000, 900000, 1100000, 1000000, 1000000],
            []),
    "LUCK": ("Lucky Cement Limited", "Cement",
             [900, 905, 898, 910, 915, 912, 880, 910, 905, 908, 912, 915],
             [300000, 310000, 290000, 305000, 300000, 295000,
              800000, 420000, 310000, 300000, 305000, 298000],
             [6]),
    "SYS": ("Systems Limited", "IT",
            [400, 404, 408, 406, 412, 418, 425, 421, 428, 435, 441, 448],
            [500000, 510000, 495000, 505000, 520000, 530000,
             515000, 500000, 540000, 525000, 510000, 505000],
            []),
}

EVENTS = [
    ("2026-11-09", "HBL", "Quarterly profit announced above analyst expectations"),
    ("2026-11-10", "LUCK", "Government announces new cement export duty"),
    ("2026-11-12", "SYS", "Company signs a large overseas software contract"),
    ("2026-11-16", "HBL", "Central bank announces its policy rate decision"),
]

# (investor, type, symbol, quantity, price, date)
TRADES = [
    ("I001", "BUY", "HBL", 500, 151.5, "2026-11-03"),
    ("I001", "BUY", "HBL", 200, 152.0, "2026-11-04"),
    ("I001", "BUY", "LUCK", 100, 910.0, "2026-11-05"),
    ("I001", "BUY", "HBL", 300, 153.0, "2026-11-06"),
    ("I001", "SELL", "HBL", 300, 161.0, "2026-11-09"),
    ("I001", "BUY", "LUCK", 50, 885.0, "2026-11-10"),
    ("I001", "BUY", "SYS", 100, 428.0, "2026-11-12"),
    ("I001", "SELL", "HBL", 200, 158.0, "2026-11-13"),
    ("I002", "BUY", "SYS", 200, 400.0, "2026-11-02"),
    ("I002", "BUY", "SYS", 100, 412.0, "2026-11-06"),
    ("I002", "BUY", "LUCK", 40, 908.0, "2026-11-11"),
    ("I002", "SELL", "SYS", 150, 441.0, "2026-11-16"),
]


def create_sample_data(system):
    system.add_investor("I001", "Ali Khan", 1000000)
    system.add_investor("I002", "Sara Ahmed", 750000)

    for symbol, (company, sector, closes, volumes, wide_days) in STOCK_SERIES.items():
        system.add_stock(symbol, company, sector, closes[-1])
        previous_close = closes[0] * 0.99  # opening price of the first day
        for i, date in enumerate(DATES):
            open_price = round(previous_close, 2)
            close = closes[i]
            top, bottom = max(open_price, close), min(open_price, close)
            if i in wide_days:
                high, low = round(top * 1.03, 2), round(bottom * 0.96, 2)
            else:
                high, low = round(top * 1.01, 2), round(bottom * 0.99, 2)
            system.add_market_data(symbol, date, open_price, high, low, close, volumes[i])
            previous_close = close

    for date, symbol, description in EVENTS:
        system.add_event(date, symbol, description)

    for investor_id, kind, symbol, quantity, price, date in TRADES:
        system.record_transaction(kind, investor_id, symbol, quantity, price, date)
