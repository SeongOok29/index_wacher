"""
collect_hourly.py — 시간당 갱신 데이터 수집
출력: data/hourly.json  (프론트 데이터 계약: tickers / leads / macro / updated_at)

소스
- 네이버 증권 비공식 API : KOSPI·KOSDAQ 지수, USD/KRW (준실시간)
- yfinance               : 나스닥, VIX, SOX, 대만가권, 구리, WTI, DXY, USD/CNY, 미국채
- 국가물류통합정보센터    : BDI·CCFI (일 1회 갱신되지만 가벼워서 매시간 체크)

원칙: 어떤 소스가 실패해도 전체가 죽지 않는다. 실패 항목은 직전 JSON 값을 유지한다.
"""
import json, os, datetime, traceback
import requests

from data_contract import merge_hourly_contract

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "hourly.json")
UA = {"User-Agent": "Mozilla/5.0 (dashboard; personal use)"}
REPORTED_FAILURES = set()

# ──────────────────────────────────────────────
def prev_json():
    try:
        with open(OUT, encoding="utf-8") as f:
            return merge_hourly_contract(json.load(f))
    except Exception:
        return merge_hourly_contract()

def naver_index(code, n=24):
    """네이버 지수 시세: 최근 n개 종가 + 등락률"""
    url = f"https://m.stock.naver.com/api/index/{code}/price?pageSize={n}&page=1"
    rows = requests.get(url, headers=UA, timeout=10).json()
    closes = [float(r["closePrice"].replace(",", "")) for r in reversed(rows)]
    last, prev = closes[-1], closes[-2]
    return {"px": last, "chg": round((last / prev - 1) * 100, 2), "spark": closes}

def naver_fx(code="FX_USDKRW", n=24):
    url = f"https://api.stock.naver.com/marketindex/exchange/{code}/prices?page=1&pageSize={n}"
    rows = requests.get(url, headers=UA, timeout=10).json()
    closes = [float(r["closePrice"].replace(",", "")) for r in reversed(rows)]
    last, prev = closes[-1], closes[-2]
    return {"px": last, "chg": round((last / prev - 1) * 100, 2), "spark": closes}

def yf_last(ticker, n=20):
    """yfinance 종가 시계열 (미국지표는 전일 종가 기준)"""
    import yfinance as yf
    h = yf.Ticker(ticker).history(period="2mo")["Close"].dropna()
    closes = [round(float(v), 3) for v in h.tail(n)]
    last, prev = closes[-1], closes[-2]
    return {"px": last, "chg": round((last / prev - 1) * 100, 2), "spark": closes}

def yf_yield(ticker="^TNX", n=20):
    """미국채 수익률. yfinance ^TNX는 이미 퍼센트 단위 값이다."""
    import yfinance as yf
    h = yf.Ticker(ticker).history(period="2mo")["Close"].dropna()
    closes = [round(float(v), 3) for v in h.tail(n)]
    last, prev = closes[-1], closes[-2]
    return {"px": last, "chg": round(last - prev, 2), "spark": closes}

def nlic_bdi():
    """국가물류통합정보센터 BDI/CCFI 테이블 스크래핑"""
    # The page mixes years and table values. Until a stable selector/API is
    # identified, keep the previous contract value instead of publishing bad data.
    raise ValueError("BDI/CCFI parser disabled until stable source mapping is confirmed")

# ──────────────────────────────────────────────
def safe(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except Exception as exc:
        name = getattr(fn, "__name__", str(fn))
        if name not in REPORTED_FAILURES:
            REPORTED_FAILURES.add(name)
            if os.environ.get("DEBUG_COLLECTORS"):
                traceback.print_exc()
            else:
                print(f"{name} failed: {exc}")
        return None

def main():
    prev = prev_json()
    prev_map = {t["id"]: t for t in prev.get("tickers", []) + prev.get("leads", [])}
    degraded = []

    def keep(id_, fresh, name, **extra):
        """신규 수집 성공 시 갱신, 실패 시 직전 값 유지"""
        if fresh:
            return {"id": id_, "name": name, **fresh, **extra}
        old = prev_map.get(id_)
        degraded.append(id_)
        if old:
            old = dict(old)
            if id_ in ("BDI", "CCFI") and old.get("px") == 0:
                old["px"] = None
                old["cmt"] = "데이터 대기"
            return old
        return {"id": id_, "name": name, "px": None, "chg": 0, "spark": [0, 0], **extra}

    kospi  = safe(naver_index, "KOSPI")
    kosdaq = safe(naver_index, "KOSDAQ")
    usdkrw = safe(naver_fx, "FX_USDKRW")
    nq  = safe(yf_last, "^IXIC")
    vix = safe(yf_last, "^VIX")

    tickers = [
        keep("KOSPI",  kospi,  "KOSPI"),
        keep("KOSDAQ", kosdaq, "KOSDAQ"),
        keep("USDKRW", usdkrw, "USD/KRW", d=1),
        keep("NQ",     nq,     "나스닥 (전일)"),
        keep("VIX",    vix,    "VIX (전일)", inv=1),
    ]

    def cmt(id_, chg):
        """타일 자동 코멘트 — 한 줄 해석 로직"""
        up = chg is not None and chg > 0
        return {
            "SOX":  "반도체 벨트 강세, 삼전·하이닉스 우호적" if up else "반도체 조정, 대형주 부담",
            "TWII": "아시아 IT 동조 흐름 유지" if up else "아시아 IT 동반 약세",
            "BDI":  "원자재 물동량 확대, 해운·조선 우호적" if up else "물동량 둔화 신호",
            "CCFI": "완제품 운임 상승, 수출 단가 우호적" if up else "컨테이너 운임 약세",
            "HG":   "Dr.Copper 상승, 제조업 수요 견조" if up else "구리 약세, 제조업 수요 둔화 주의",
            "WTI":  "유가 상승, 수입물가 부담" if up else "유가 안정, 비용 부담 완화",
        }.get(id_, "")

    sox  = safe(yf_last, "^SOX")
    twii = safe(yf_last, "^TWII")
    hg   = safe(yf_last, "HG=F")
    wti  = safe(yf_last, "CL=F")
    bdi_raw = safe(nlic_bdi)
    bdi = ccfi = None
    if bdi_raw:
        bdi  = {"px": bdi_raw[0], "chg": round((bdi_raw[0]/bdi_raw[1]-1)*100, 2), "spark": bdi_raw[:1]*20, "d": 0}
        ccfi = {"px": bdi_raw[2], "chg": round((bdi_raw[2]/bdi_raw[3]-1)*100, 2), "spark": bdi_raw[2:3]*20}
        # NOTE: 히스토리 스파크는 daily 수집에서 누적 저장 후 대체 (Phase 1 TODO)

    leads = []
    for id_, fresh, name in [("SOX", sox, "필라델피아 반도체"), ("TWII", twii, "대만 가권"),
                             ("BDI", bdi, "BDI 발틱운임"), ("CCFI", ccfi, "CCFI 컨테이너"),
                             ("HG", hg, "구리 선물"), ("WTI", wti, "WTI 유가")]:
        row = keep(id_, fresh, name)
        row["cmt"] = "데이터 대기" if row.get("px") is None else cmt(id_, row.get("chg"))
        if id_ == "WTI":
            row["inv"] = 1
        leads.append(row)

    dxy  = safe(yf_last, "DX-Y.NYB")
    cny  = safe(yf_last, "USDCNY=X")
    t10  = safe(yf_yield, "^TNX")
    macro = []
    if dxy: macro.append({"name": "달러인덱스 DXY", "v": dxy["px"], "chg": dxy["chg"]})
    if cny: macro.append({"name": "USD/CNY", "v": cny["px"], "chg": cny["chg"]})
    if t10:
        macro.append({"name": "미국채 10Y", "v": f"{t10['px']:.2f}%", "chg": t10["chg"], "raw": -1})
    # 10Y-2Y: FRED 무키 CSV (T10Y2Y)
    try:
        csv = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=T10Y2Y",
                           headers=UA, timeout=15).text.strip().splitlines()
        vals = [r.split(",") for r in csv[1:] if r.split(",")[1] not in (".", "")]
        cur, before = float(vals[-1][1]), float(vals[-2][1])
        macro.append({"name": "10Y−2Y 스프레드", "v": f"{'+' if cur>=0 else ''}{cur}%p",
                      "chg": round(cur - before, 2), "raw": 1 if cur >= 0 else -1})
    except Exception as exc:
        print(f"T10Y2Y failed: {exc}")
    if not macro:
        macro = prev.get("macro", [])

    out = merge_hourly_contract({
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "DEGRADED" if degraded else "LIVE",
        "degraded_sources": degraded,
        "tickers": tickers,
        "leads": leads,
        "macro": macro,
    }, previous=prev)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("hourly.json written")

if __name__ == "__main__":
    main()
