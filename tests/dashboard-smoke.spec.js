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
