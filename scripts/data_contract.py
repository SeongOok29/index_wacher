import copy
import datetime as dt
from numbers import Number


def utc_now_iso():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def business_labels(count):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    labels = []
    day = today
    while len(labels) < count:
        if day.weekday() < 5:
            labels.append(f"{day.month}/{day.day}")
        day -= dt.timedelta(days=1)
    return list(reversed(labels))


def month_labels(count):
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().replace(day=1)
    labels = []
    year, month = today.year, today.month
    for _ in range(count):
        labels.append(f"{str(year)[2:]}.{month}")
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    return list(reversed(labels))


def series(start, count, step):
    return [round(start + i * step, 3) for i in range(count)]


def default_hourly():
    return {
        "updated_at": utc_now_iso(),
        "status": "DEGRADED",
        "tickers": [
            {"id": "KOSPI", "name": "KOSPI", "px": None, "chg": 0, "spark": [0, 0]},
            {"id": "KOSDAQ", "name": "KOSDAQ", "px": None, "chg": 0, "spark": [0, 0]},
            {"id": "USDKRW", "name": "USD/KRW", "px": None, "chg": 0, "spark": [0, 0], "d": 1, "inv": 1},
            {"id": "NQ", "name": "Nasdaq", "px": None, "chg": 0, "spark": [0, 0]},
            {"id": "VIX", "name": "VIX", "px": None, "chg": 0, "spark": [0, 0], "inv": 1},
        ],
        "leads": [
            {"id": "SOX", "name": "Philadelphia Semiconductor", "px": None, "chg": 0, "spark": [0, 0], "cmt": "데이터 대기"},
            {"id": "TWII", "name": "Taiwan Weighted", "px": None, "chg": 0, "spark": [0, 0], "cmt": "데이터 대기"},
            {"id": "BDI", "name": "BDI Baltic Dry", "px": None, "chg": 0, "spark": [0, 0], "cmt": "데이터 대기", "d": 0},
            {"id": "CCFI", "name": "CCFI Container", "px": None, "chg": 0, "spark": [0, 0], "cmt": "데이터 대기"},
            {"id": "HG", "name": "Copper Futures", "px": None, "chg": 0, "spark": [0, 0], "cmt": "데이터 대기"},
            {"id": "WTI", "name": "WTI Crude", "px": None, "chg": 0, "spark": [0, 0], "cmt": "데이터 대기", "inv": 1},
        ],
        "macro": [
            {"name": "달러인덱스 DXY", "v": 0, "chg": 0},
            {"name": "USD/CNY", "v": 0, "chg": 0},
            {"name": "미국채 10Y", "v": "0.00%", "chg": 0, "raw": -1},
        ],
    }


def default_daily():
    d20 = business_labels(20)
    d30 = business_labels(30)
    d40 = business_labels(40)
    m24 = month_labels(24)
    m120 = month_labels(120)
    return {
        "updated_at": utc_now_iso(),
        "status": "DEGRADED",
        "flow": {
            "dates": d20,
            "foreign": [0] * len(d20),
            "inst": [0] * len(d20),
            "indiv": [0] * len(d20),
            "pension": [0] * len(d20),
            "fhold": [0] * len(d20),
        },
        "export": {
            "labels": m24,
            "yoy": [0] * len(m24),
            "semi": [0] * len(m24),
            "kospi": [0] * len(m24),
            "next_release": next_export_release_label(),
        },
        "breadth": {
            "adr": [100] * len(d40),
            "adr_now": 100,
            "up_cnt": 0,
            "down_cnt": 0,
            "flat_cnt": 0,
            "hi52": [0] * 20,
            "lo52": [0] * 20,
        },
        "valuation": {
            "dates": m120,
            "pbr": [1.0] * len(m120),
            "pbr_now": 1.0,
            "pbr_pctile": 50,
            "per_now": 0,
            "per_avg": 0,
            "div_now": 0,
            "div_avg": 0,
        },
        "sectors": [
            {"name": "전기전자", "cap": 1, "chg": 0},
            {"name": "금융업", "cap": 1, "chg": 0},
            {"name": "서비스업", "cap": 1, "chg": 0},
            {"name": "운수장비", "cap": 1, "chg": 0},
        ],
        "risk": {
            "dates": d30,
            "margin": [0] * len(d30),
            "short_ratio": [0] * len(d30),
            "vkospi": [0] * len(d30),
        },
    }


def next_export_release_label():
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    if today.day < 11:
        return f"{today.month}월 11일 (1~10일 누계)"
    if today.day < 21:
        return f"{today.month}월 21일 (1~20일 누계)"
    year = today.year + (today.month // 12)
    month = today.month % 12 + 1
    _ = year
    return f"{month}월 1일 (월간 잠정)"


def is_number(value):
    return isinstance(value, Number) and not isinstance(value, bool)


def non_empty_list(value):
    return isinstance(value, list) and len(value) > 0


def valid_same_length(obj, keys):
    if not isinstance(obj, dict):
        return False
    lengths = []
    for key in keys:
        value = obj.get(key)
        if not non_empty_list(value):
            return False
        lengths.append(len(value))
    return len(set(lengths)) == 1


def deep_merge(default, incoming):
    if incoming is None:
        return copy.deepcopy(default)
    if isinstance(default, dict):
        out = copy.deepcopy(default)
        if not isinstance(incoming, dict):
            return out
        for key, value in incoming.items():
            if key in out:
                out[key] = deep_merge(out[key], value)
            elif value is not None:
                out[key] = copy.deepcopy(value)
        return out
    if isinstance(default, list):
        return copy.deepcopy(incoming) if non_empty_list(incoming) else copy.deepcopy(default)
    return copy.deepcopy(default if incoming is None else incoming)


def merge_rows(default_rows, incoming_rows, key):
    incoming_by_key = {
        row.get(key): row
        for row in incoming_rows or []
        if isinstance(row, dict) and row.get(key) is not None
    }
    merged = []
    for default_row in default_rows:
        incoming = incoming_by_key.get(default_row.get(key))
        row = deep_merge(default_row, incoming)
        if isinstance(incoming, dict) and "px" in incoming and incoming["px"] is None:
            row["px"] = None
        if row.get("px") is not None and not is_number(row.get("px")):
            row["px"] = default_row.get("px", 0)
        if not is_number(row.get("chg")):
            row["chg"] = default_row.get("chg", 0)
        if "spark" in default_row and not non_empty_list(row.get("spark")):
            row["spark"] = copy.deepcopy(default_row["spark"])
        merged.append(row)
    known = {row.get(key) for row in merged}
    for row_key, row in incoming_by_key.items():
        if row_key not in known:
            merged.append(row)
    return merged


def merge_hourly_contract(incoming=None, previous=None):
    base = deep_merge(default_hourly(), previous or {})
    merged = deep_merge(base, incoming or {})
    merged["tickers"] = merge_rows(base["tickers"], (incoming or {}).get("tickers") or merged.get("tickers"), "id")
    merged["leads"] = merge_rows(base["leads"], (incoming or {}).get("leads") or merged.get("leads"), "id")
    if not non_empty_list(merged.get("macro")):
        merged["macro"] = base["macro"]
    if not merged.get("updated_at"):
        merged["updated_at"] = utc_now_iso()
    validate_hourly_contract(merged)
    return merged


def merge_daily_contract(incoming=None, previous=None):
    base = deep_merge(default_daily(), previous or {})
    merged = deep_merge(base, incoming or {})
    default = default_daily()

    if not valid_same_length(merged.get("flow"), ["dates", "foreign", "inst", "indiv", "pension", "fhold"]):
        merged["flow"] = base.get("flow") if valid_same_length(base.get("flow"), ["dates", "foreign", "inst", "indiv", "pension", "fhold"]) else default["flow"]
    if not valid_same_length(merged.get("export"), ["labels", "yoy", "semi", "kospi"]):
        merged["export"] = base.get("export") if valid_same_length(base.get("export"), ["labels", "yoy", "semi", "kospi"]) else default["export"]
    if not valid_same_length({"dates": list(range(len(merged.get("breadth", {}).get("adr", [])))), "adr": merged.get("breadth", {}).get("adr", [])}, ["dates", "adr"]):
        merged["breadth"] = base.get("breadth") or default["breadth"]
    if not valid_same_length(merged.get("valuation"), ["dates", "pbr"]):
        merged["valuation"] = base.get("valuation") if valid_same_length(base.get("valuation"), ["dates", "pbr"]) else default["valuation"]
    if not non_empty_list(merged.get("sectors")):
        merged["sectors"] = base.get("sectors") or default["sectors"]
    if not valid_same_length(merged.get("risk"), ["dates", "margin", "short_ratio", "vkospi"]):
        merged["risk"] = base.get("risk") if valid_same_length(base.get("risk"), ["dates", "margin", "short_ratio", "vkospi"]) else default["risk"]

    if not is_number(merged["breadth"].get("adr_now")):
        merged["breadth"]["adr_now"] = merged["breadth"]["adr"][-1]
    if "next_release" not in merged["export"]:
        merged["export"]["next_release"] = next_export_release_label()
    if not merged.get("updated_at"):
        merged["updated_at"] = utc_now_iso()
    validate_daily_contract(merged)
    return merged


def validate_hourly_contract(data):
    if not isinstance(data, dict):
        raise ValueError("hourly data must be an object")
    if not data.get("updated_at"):
        raise ValueError("hourly.updated_at is required")
    for group in ("tickers", "leads", "macro"):
        if not non_empty_list(data.get(group)):
            raise ValueError(f"hourly.{group} must be a non-empty list")
    for row in data["tickers"] + data["leads"]:
        if not isinstance(row, dict) or not row.get("id") or not row.get("name"):
            raise ValueError("hourly rows require id and name")
        if row.get("px") is not None and not is_number(row.get("px")):
            raise ValueError(f"hourly row {row.get('id')} requires numeric px or null")
        if not is_number(row.get("chg")):
            raise ValueError(f"hourly row {row.get('id')} requires numeric px and chg")
        if not non_empty_list(row.get("spark")):
            raise ValueError(f"hourly row {row.get('id')} requires spark")
    return True


def validate_daily_contract(data):
    if not isinstance(data, dict):
        raise ValueError("daily data must be an object")
    if not data.get("updated_at"):
        raise ValueError("daily.updated_at is required")
    if not valid_same_length(data.get("flow"), ["dates", "foreign", "inst", "indiv", "pension", "fhold"]):
        raise ValueError("daily.flow arrays must be non-empty and same length")
    if not valid_same_length(data.get("export"), ["labels", "yoy", "semi", "kospi"]):
        raise ValueError("daily.export arrays must be non-empty and same length")
    breadth = data.get("breadth")
    if not isinstance(breadth, dict) or not non_empty_list(breadth.get("adr")):
        raise ValueError("daily.breadth.adr must be non-empty")
    if not non_empty_list(breadth.get("hi52")) or not non_empty_list(breadth.get("lo52")):
        raise ValueError("daily.breadth hi52/lo52 must be non-empty")
    if not valid_same_length(data.get("valuation"), ["dates", "pbr"]):
        raise ValueError("daily.valuation arrays must be non-empty and same length")
    if not non_empty_list(data.get("sectors")):
        raise ValueError("daily.sectors must be non-empty")
    if not valid_same_length(data.get("risk"), ["dates", "margin", "short_ratio", "vkospi"]):
        raise ValueError("daily.risk arrays must be non-empty and same length")
    return True
