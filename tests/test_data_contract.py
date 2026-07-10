import json
import tempfile
import unittest
from pathlib import Path

from scripts.data_contract import (
    merge_daily_contract,
    merge_hourly_contract,
    validate_daily_contract,
    validate_hourly_contract,
)


class DataContractTests(unittest.TestCase):
    def test_merge_daily_contract_replaces_null_sections_with_valid_defaults(self):
        daily = merge_daily_contract(
            {
                "updated_at": "2026-07-10T17:30:12+00:00",
                "flow": None,
                "export": None,
                "breadth": None,
                "valuation": None,
                "sectors": None,
                "risk": {"dates": ["7/10"], "margin": [], "short_ratio": [], "vkospi": []},
            }
        )

        self.assertEqual(daily["updated_at"], "2026-07-10T17:30:12+00:00")
        self.assertGreaterEqual(len(daily["flow"]["dates"]), 1)
        self.assertEqual(len(daily["flow"]["foreign"]), len(daily["flow"]["dates"]))
        self.assertGreaterEqual(len(daily["export"]["labels"]), 1)
        self.assertGreaterEqual(len(daily["breadth"]["adr"]), 1)
        self.assertGreaterEqual(len(daily["valuation"]["pbr"]), 1)
        self.assertGreaterEqual(len(daily["sectors"]), 1)
        self.assertEqual(len(daily["risk"]["margin"]), len(daily["risk"]["dates"]))
        validate_daily_contract(daily)

    def test_merge_hourly_contract_keeps_valid_live_values_and_fills_missing_macro(self):
        hourly = merge_hourly_contract(
            {
                "updated_at": "2026-07-10T17:30:08+00:00",
                "tickers": [
                    {"id": "KOSPI", "name": "KOSPI", "px": 7475.94, "chg": 2.52, "spark": [7291.91, 7475.94]}
                ],
                "leads": [],
                "macro": [],
            }
        )

        self.assertEqual(hourly["tickers"][0]["px"], 7475.94)
        self.assertGreaterEqual(len(hourly["tickers"]), 5)
        self.assertGreaterEqual(len(hourly["leads"]), 6)
        self.assertGreaterEqual(len(hourly["macro"]), 3)
        validate_hourly_contract(hourly)

    def test_validation_rejects_malformed_daily_json_file(self):
        malformed = {"updated_at": "2026-07-10T17:30:12+00:00", "flow": None}

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "daily.json"
            path.write_text(json.dumps(malformed), encoding="utf-8")
            with self.assertRaises(ValueError):
                validate_daily_contract(json.loads(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
