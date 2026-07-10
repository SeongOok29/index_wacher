# K-MACRO TERMINAL

한국증시 매크로/수급 대시보드. 무료 공개 데이터만으로 구동되는 GitHub Pages 정적 사이트.

## 구조
```
index.html                  대시보드 (단일 파일, ECharts)
data/hourly.json            시세·선행지표 스냅샷 (시간당)
data/daily.json             수급·체력·밸류에이션 (일 1회)
scripts/collect_hourly.py   네이버 API + yfinance 수집
scripts/collect_daily.py    pykrx + 관세청 API 수집
.github/workflows/          자동 갱신 (cron)
```

## 데이터 계층
| 레이어 | 내용 | 소스 | 주기 |
|---|---|---|---|
| Ⅰ 시장 개요 | KOSPI·KOSDAQ·환율·나스닥·VIX | 네이버/yfinance | 1h |
| Ⅱ 수급 | 외국인·기관·개인·연기금 순매수 | pykrx(KRX) | 1d |
| Ⅲ 글로벌 선행 | 수출잠정치·SOX·BDI·구리·금리 | 관세청/yfinance/nlic | 1h~10d |
| Ⅳ 시장 체력 | ADR·등락종목·52주 신고저 | pykrx | 1d |
| Ⅴ 밸류에이션 | PBR 10년 밴드·PER·배당 | pykrx | 1d |
| Ⅵ 섹터 | 업종 트리맵 | pykrx | 1d |
| Ⅶ 리스크 | 신용잔고·공매도·VKOSPI | 금투협/KRX | 1d |

## 배포
1. 레포 생성 → 이 파일들 push
2. Settings → Pages → Branch: `main` / root 지정
3. (선택) 공공데이터포털에서 '관세청 수출 10일 단위 잠정치' 활용신청 → 키를
   Settings → Secrets → `CUSTOMS_API_KEY` 로 등록
4. Actions 탭에서 두 워크플로우 수동 실행(workflow_dispatch)으로 초기 데이터 생성

## 로컬 시연
`index.html`을 그냥 열면 목데이터로 전체 화면이 렌더됩니다.
`data/*.json`이 있으면 자동으로 실데이터가 우선합니다.

## 실패 격리 원칙
- 소스 하나가 죽어도 나머지 패널은 정상 동작
- 수집 실패 항목은 직전 JSON 값 유지 (대시보드가 깨지지 않음)
- 갱신 2시간 초과 시 헤더 뱃지가 LIVE → DELAYED로 전환
