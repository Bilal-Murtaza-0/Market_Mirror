"""
storage.py - Saves and loads all data in one JSON file (data persistence).
File problems become a MarketError, so the program never crashes.
"""

import json
import os

from models import MarketError


class DataStorage:
    def __init__(self, filename="marketmirror_data.json"):
        self.filename = filename

    def exists(self):
        return os.path.exists(self.filename)

    def save(self, system):
        try:
            with open(self.filename, "w", encoding="utf-8") as file:
                json.dump(system.export_data(), file, indent=2)
        except OSError as problem:
            raise MarketError(f"Could not save the data file: {problem}")

    def load(self, system):
        try:
            with open(self.filename, "r", encoding="utf-8") as file:
                data = json.load(file)
            system.import_data(data)
        except OSError as problem:
            raise MarketError(f"Could not read the data file: {problem}")
        except (ValueError, KeyError, TypeError):
            # ValueError also covers broken JSON text
            raise MarketError("The data file is damaged or incomplete.")
