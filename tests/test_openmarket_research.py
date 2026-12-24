import unittest
from datetime import datetime, timezone
from openmarket_research import normalize, render_evidence

NOW = datetime(2026, 12, 24, 14, 30, tzinfo=timezone.utc)

def sample():
    return {"asOf": "2026-12-24T14:29:00Z",
            "selector": {"symbol": "BTCUSDT", "exchange": "BINANCE_FUTURES", "interval": "HOUR"},
            "values": [{"metric": "rsi", "ok": True, "value": 65,
                        "unit": "score_0_100", "data_age_seconds": 5}]}

class OpenMarketTests(unittest.TestCase):
    def test_age_includes_export_delay(self):
        result = normalize({"data": sample()}, NOW)
        self.assertEqual(result["metrics"][0]["age_seconds"], 65)
        self.assertIn("RSI", render_evidence(result))

    def test_stale_and_wrong_units_rejected(self):
        data = sample()
        data["values"][0]["data_age_seconds"] = 900
        self.assertEqual(normalize(data, NOW)["status"], "unavailable")
        data["values"][0]["data_age_seconds"] = 0
        data["values"][0]["unit"] = "percent"
        self.assertEqual(normalize(data, NOW)["status"], "unavailable")

    def test_future_and_invalid_timestamps(self):
        for value in ("2026-12-25T00:00:00Z", "2026-12-24T14:29:00", None):
            data = sample()
            data["asOf"] = value
            with self.assertRaises(ValueError):
                normalize(data, NOW)

    def test_invalid_numbers_and_duplicates(self):
        data = sample()
        data["values"] += [dict(data["values"][0])]
        self.assertEqual(len(normalize(data, NOW)["metrics"]), 1)
        for value in (float("nan"), True, 101, -1):
            data = sample()
            data["values"][0]["value"] = value
            self.assertEqual(normalize(data, NOW)["status"], "unavailable")

    def test_missing_selector(self):
        with self.assertRaises(ValueError):
            normalize({"asOf": "2026-12-24T14:29:00Z"}, NOW)

if __name__ == "__main__":
    unittest.main()
