"""
collect_daily.py — 장 마감 후 일 1회 갱신 데이터 수집
출력: data/daily.json  (프론트 계약: flow / export / breadth / valuation / sectors / risk)

소스
- pykrx      : 투자자별 수급, 전종목 등락(ADR·신고저가), 지수 PER/PBR/배당, 업종, 공매도
- 관세청 API : 수출 10일 단위 잠정치 (공공데이터포털 키 필요, Secrets: CUSTOMS_API_KEY)
- 금투협     : 신용융자잔고 (스크래핑, Phase 1에서 셀렉터 확정)

실행 권장 시각: KST 18:30 이후 (KRX 일별 데이터 확정 후)
"""
import json, os, datetime, traceback
import requests

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "daily.json")
CUSTOMS_KEY = os.environ.get("CUSTOMS_API_KEY", "")

def kst_today():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))

def biz_days(n):
    """최근 n 영업일 (주말 제외 근사; pykrx 조회 시 자동 필터됨)"""
    end = kst_today().date()
    days, d = [], end
    while len(days) < n:
        if d.weekday() < 5:
            days.append(d)
        d -= datetime.timedelta(days=1)
    return list(reversed(days))

def safe(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except Exception:
        traceback.print_exc()
        return None

# ── Ⅱ 수급 ────────────────────────────────────
def collect_flow():
    from pykrx import stock
    days = biz_days(20)
    s, e = days[0].strftime("%Y%m%d"), days[-1].strftime("%Y%m%d")
    df = stock.get_market_trading_value_by_date(s, e, "KOSPI")  # 단위: 원
    eok = lambda col: [round(v / 1e8) for v in df[col]]         # → 억원
    dates = [d.strftime("%-m/%-d") if os.name != "nt" else d.strftime("%m/%d")
             for d in df.index.date]
    # 외국인 보유비중: 시총 상위집계로 근사 (KRX 전체 통계는 Phase 1에서 정밀화)
    return {
        "dates": dates,
        "foreign": eok("외국인합계") if "외국인합계" in df else eok("외국인"),
        "inst": eok("기관합계"),
        "indiv": eok("개인"),
        "pension": eok("연기금") if "연기금" in df else [0] * len(df),
        "fhold": [],  # TODO Phase 1: get_exhaustion_rates_of_foreign_investment 누적
    }

# ── Ⅲ 수출 잠정치 ─────────────────────────────
def collect_export():
    """관세청 10일 단위 잠정치 → YoY 시계열. 키 없으면 None(프론트가 직전 값 유지)"""
    if not CUSTOMS_KEY:
        print("CUSTOMS_API_KEY 미설정 — 수출 패널 스킵")
        return None
    url = "https://apis.data.go.kr/1220000/Itemtrade/getItemtradeList"  # Phase 1: 10일 단위 엔드포인트로 교체
    # TODO Phase 1:
    #  1) '수출 주요품목별 10일 단위 잠정치' 오퍼레이션 호출
    #  2) 전체 + 반도체 수출금액 추출 → 전년 동기 대비 YoY 계산
    #  3) 최근 24개 구간 시계열 + next_release 날짜 계산
    return None

def next_release_label():
    t = kst_today()
    d = t.day
    if d < 11:   return f"{t.month}월 11일 (1~10일 누계)"
    if d < 21:   return f"{t.month}월 21일 (1~20일 누계)"
    nxt = (t.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
    return f"{nxt.month}월 1일 (월간 잠정)"

# ── Ⅳ 시장 체력 ───────────────────────────────
def collect_breadth():
    from pykrx import stock
    days = biz_days(40)
    adr, ups, downs = [], None, None
    hi52, lo52 = [], []
    up_hist, dn_hist = [], []
    for d in days:
        ds = d.strftime("%Y%m%d")
        df = safe(stock.get_market_ohlcv, ds, market="KOSPI")
        if df is None or df.empty:
            continue
        chg = df["등락률"]
        u, dn = int((chg > 0).sum()), int((chg < 0).sum())
        up_hist.append(u); dn_hist.append(dn)
        if len(up_hist) >= 20:
            adr.append(round(sum(up_hist[-20:]) / max(1, sum(dn_hist[-20:])) * 100, 1))
        ups, downs = u, dn
        flat = int((chg == 0).sum())
    # 52주 신고/신저: 최근 20일치는 무거우므로 금일만 정밀 계산, 히스토리는 누적 저장 (Phase 1)
    return {
        "adr": adr, "adr_now": adr[-1] if adr else None,
        "up_cnt": ups, "down_cnt": downs, "flat_cnt": flat,
        "hi52": hi52 or [0] * 20, "lo52": lo52 or [0] * 20,
    }

# ── Ⅴ 밸류에이션 ──────────────────────────────
def collect_valuation():
    from pykrx import stock
    end = kst_today().strftime("%Y%m%d")
    start = (kst_today() - datetime.timedelta(days=365 * 10)).strftime("%Y%m%d")
    df = stock.get_index_fundamental(start, end, "1001", freq="m")  # KOSPI 월간
    pbr = [round(float(v), 3) for v in df["PBR"] if v > 0]
    dates = [d.strftime("%y.%m") for d in df.index]
    now = df.iloc[-1]
    rank = sum(1 for v in pbr if v < now["PBR"]) / len(pbr)
    return {
        "dates": dates, "pbr": pbr,
        "pbr_now": round(float(now["PBR"]), 2),
        "pbr_pctile": round(rank * 100),
        "per_now": round(float(now["PER"]), 1),
        "per_avg": round(sum(df["PER"]) / len(df), 1),
        "div_now": round(float(now["배당수익률"]), 2),
        "div_avg": round(sum(df["배당수익률"]) / len(df), 2),
    }

# ── Ⅵ 섹터 ────────────────────────────────────
SECTOR_TICKERS = {  # KRX 업종지수 (대표 16개)
    "1013": "전기전자", "1015": "운수장비", "1021": "금융업", "1008": "화학",
    "1009": "의약품", "1011": "철강금속", "1012": "기계", "1016": "유통업",
    "1017": "전기가스", "1018": "건설업", "1019": "운수창고", "1020": "통신업",
    "1022": "은행", "1024": "증권", "1025": "보험", "1026": "서비스업",
}
def collect_sectors():
    from pykrx import stock
    d = biz_days(1)[-1].strftime("%Y%m%d")
    out = []
    for tk, name in SECTOR_TICKERS.items():
        try:
            df = stock.get_index_ohlcv((kst_today()-datetime.timedelta(days=10)).strftime("%Y%m%d"), d, tk)
            chg = round(float(df["종가"].iloc[-1] / df["종가"].iloc[-2] - 1) * 100, 2)
            out.append({"name": name, "cap": float(df["거래대금"].iloc[-1]) / 1e8, "chg": chg})
        except Exception:
            continue
    return out or None

# ── Ⅶ 리스크 ──────────────────────────────────
def collect_risk():
    from pykrx import stock
    days = biz_days(30)
    s, e = days[0].strftime("%Y%m%d"), days[-1].strftime("%Y%m%d")
    dates = [d.strftime("%-m/%-d") if os.name != "nt" else d.strftime("%m/%d") for d in days]
    risk = {"dates": dates, "margin": [], "short_ratio": [], "vkospi": []}
    # 공매도 비중 (pykrx shorting API)
    try:
        sh = stock.get_shorting_value_by_date(s, e, "KOSPI")
        risk["short_ratio"] = [round(float(v), 2) for v in sh["비중"]] if "비중" in sh else []
    except Exception:
        traceback.print_exc()
    # TODO Phase 1: 금투협 신용융자잔고 스크래핑 / VKOSPI (KRX 파생 지수)
    return risk

# ──────────────────────────────────────────────
def main():
    prev = {}
    try:
        with open(OUT, encoding="utf-8") as f:
            prev = json.load(f)
    except Exception:
        pass

    out = {"updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    for key, fn in [("flow", collect_flow), ("export", collect_export),
                    ("breadth", collect_breadth), ("valuation", collect_valuation),
                    ("sectors", collect_sectors), ("risk", collect_risk)]:
        val = safe(fn)
        out[key] = val if val else prev.get(key)   # 실패 시 직전 값 유지
    if out.get("export") is None and prev.get("export"):
        out["export"] = prev["export"]
    if isinstance(out.get("export"), dict):
        out["export"]["next_release"] = next_release_label()

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("daily.json written")

if __name__ == "__main__":
    main()
