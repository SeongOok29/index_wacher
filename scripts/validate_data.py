import json
from pathlib import Path

from data_contract import validate_daily_contract, validate_hourly_contract


ROOT = Path(__file__).resolve().parents[1]


def load_json(path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def main():
    hourly_path = ROOT / "data" / "hourly.json"
    daily_path = ROOT / "data" / "daily.json"

    if not hourly_path.exists():
        raise SystemExit("data/hourly.json is missing")
    if not daily_path.exists():
        raise SystemExit("data/daily.json is missing")

    validate_hourly_contract(load_json(hourly_path))
    validate_daily_contract(load_json(daily_path))
    print("data contract ok")


if __name__ == "__main__":
    main()
