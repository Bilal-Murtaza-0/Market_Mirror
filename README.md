# MarketMirror (simple version) - CS2012 OOP Project

Python standard library only. Keep ALL .py files in the same folder.

    python main.py              # start the program (sample data is created the first time)
    python -m unittest -v       # run the tests

Data is saved automatically in `marketmirror_data.json`. Delete that file to get fresh sample data.

## What each file does
1. models.py     - the classes: Investor, Portfolio, Stock, MarketData, MarketEvent, Transaction, BuyTransaction, SellTransaction
2. manager.py    - MarketSystem: add / update / delete / search / sort, buy and sell rules
3. analyzers.py  - Analyzer and AnomalyDetector (abstract) + the four analysis modules
4. reports.py    - investor, stock and market reports
5. storage.py    - save and load the JSON file
6. sample_data.py - demo data (2 investors, 3 stocks, 12 days each, 4 events, 12 trades)
7. main.py       - the menus
8. test_marketmirror.py - tests

## Where each OOP concept is used
1. Encapsulation: Investor (_balance), Portfolio (_holdings), Stock (_price) are private and use getters/setters with checks.
2. Inheritance: BuyTransaction and SellTransaction inherit from Transaction. All analyzers inherit from Analyzer. All detectors inherit from AnomalyDetector.
3. Abstraction: Transaction, Analyzer and AnomalyDetector are abstract (ABC with @abstractmethod).
4. Polymorphism: execute(), analyze() and detect() are written again in each subclass. See "Polymorphism demo" in the Analysis menu.

## Analysis rules
1. Price anomaly: close changes more than 5% from the previous day.
2. Volume anomaly: volume is more than 2x the stock's average.
3. Volatility anomaly: day's high/low gap is more than 6%, or two moves in a row of more than 3% in opposite directions.
4. Frequent trading: 4 trades within 7 days. Repeated behavior: same stock bought (or sold) 3 or more times.

## Notes
All prices, events and investors in the sample data are made up for testing.
Market data and events can be added by hand in the 'Market Data and Events' menu.
