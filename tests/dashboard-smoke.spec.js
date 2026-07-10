const { test, expect } = require("@playwright/test");

const hourly = {
  updated_at: "2026-07-10T17:30:08+00:00",
  tickers: [
    { id: "KOSPI", name: "KOSPI", px: 7475.94, chg: 2.52, spark: [7291.91, 7475.94] },
    { id: "KOSDAQ", name: "KOSDAQ", px: 837.43, chg: 5.47, spark: [794, 837.43] },
    { id: "USDKRW", name: "USD/KRW", px: 1502.6, chg: -0.29, spark: [1507, 1502.6], d: 1 },
    { id: "NQ", name: "나스닥", px: 26277.4, chg: 0.27, spark: [26200, 26277.4] },
    { id: "VIX", name: "VIX", px: 15.36, chg: -3.03, spark: [15.84, 15.36], inv: 1 }
  ],
  leads: [],
  macro: []
};

test("renders instead of blanking when daily json has null sections", async ({ page }) => {
  const pageErrors = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  await page.route("**/data/hourly.json", (route) =>
    route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(hourly) })
  );
  await page.route("**/data/daily.json", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        updated_at: "2026-07-10T17:30:12+00:00",
        flow: null,
        export: null,
        breadth: null,
        valuation: null,
        sectors: null,
        risk: { dates: ["7/10"], margin: [], short_ratio: [], vkospi: [] }
      })
    })
  );

  await page.goto("/");

  await expect(page.locator("#hero-grid .tick")).toHaveCount(5);
  await expect(page.locator("#flow-kpis .kpi")).toHaveCount(4);
  await expect(page.locator("#lead-tiles .sp-tile")).toHaveCount(6);
  await expect(page.locator("#hero")).toBeVisible();
  expect(pageErrors).toEqual([]);
});

test("shows preparing skeletons for degraded sections instead of zero-value charts", async ({ page }) => {
  const pageErrors = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  await page.route("**/data/hourly.json", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        ...hourly,
        status: "DEGRADED",
        degraded_sources: ["BDI", "CCFI"],
        leads: [
          { id: "SOX", name: "필라델피아 반도체", px: 13046, chg: 0.66, spark: [12900, 13046], cmt: "반도체 벨트 강세" },
          { id: "TWII", name: "대만 가권", px: 45355, chg: -0.83, spark: [45700, 45355], cmt: "아시아 IT 동반 약세" },
          { id: "BDI", name: "BDI Baltic Dry", px: null, chg: 0, spark: [0, 0], cmt: "데이터 대기" },
          { id: "CCFI", name: "CCFI Container", px: null, chg: 0, spark: [0, 0], cmt: "데이터 대기" },
          { id: "HG", name: "구리 선물", px: 6.28, chg: 1.05, spark: [6.1, 6.28], cmt: "구리 상승" },
          { id: "WTI", name: "WTI 유가", px: 71.28, chg: -1.11, spark: [72, 71.28], cmt: "유가 안정", inv: 1 }
        ]
      })
    })
  );
  await page.route("**/data/daily.json", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({
        updated_at: "2026-07-10T17:30:12+00:00",
        status: "DEGRADED",
        degraded_sources: ["flow", "export", "breadth", "valuation", "sectors"],
        flow: { dates: ["7/9", "7/10"], foreign: [0, 0], inst: [0, 0], indiv: [0, 0], pension: [0, 0], fhold: [0, 0] },
        export: { labels: ["26.6"], yoy: [0], semi: [0], kospi: [0] },
        breadth: { adr: [100], adr_now: 100, up_cnt: 0, down_cnt: 0, flat_cnt: 0, hi52: [0], lo52: [0] },
        valuation: { dates: ["26.6"], pbr: [1], pbr_now: 1, pbr_pctile: 50, per_now: 0, per_avg: 0, div_now: 0, div_avg: 0 },
        sectors: [{ name: "전기전자", cap: 1, chg: 0 }],
        risk: { dates: ["7/10"], margin: [0], short_ratio: [0], vkospi: [0] }
      })
    })
  );

  await page.goto("/");

  await expect(page.locator("#ch-flow .skeleton-state")).toContainText("준비중");
  await expect(page.locator("#ch-export .skeleton-state")).toContainText("준비중");
  await expect(page.locator("#ch-tree .skeleton-state")).toContainText("준비중");
  await expect(page.locator("#lead-tiles .sp-tile.pending")).toHaveCount(2);
  await expect(page.locator("#lead-tiles .sp-tile.pending").first()).toContainText("준비중");
  await expect(page.locator("#ch-flow canvas")).toHaveCount(0);
  await expect(page.locator("#hero-grid .tick")).toHaveCount(5);
  expect(pageErrors).toEqual([]);
});
