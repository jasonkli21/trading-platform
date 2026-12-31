import { test, expect } from "@playwright/test";

test("inspect offline provider blockers", async ({ page }) => {
  const foreign: string[] = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin === "http://127.0.0.1:8059") return route.continue();
    foreign.push(url.origin);
    return route.abort();
  });
  await page.goto("/#settings");
  const panel = page.getByRole("region", { name: "Provider readiness" });
  await expect(panel.locator("summary")).toHaveCount(7);
  await panel.getByText("FRED · observations").click();
  await expect(
    panel.getByText(/Account today/).filter({ visible: true }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  expect(foreign).toEqual([]);
});

test("distinguish stale data, outages and prior handshakes", async ({
  page,
}) => {
  await page.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== "http://127.0.0.1:8059") return route.abort();
    if (url.pathname !== "/v1/providers") return route.continue();
    const response = await route.fetch();
    const rows = await response.json();
    const success = "2026-08-04T14:00:00Z";
    for (const row of rows) {
      if (row.operation === "stream") Object.assign(row, { success });
      if (row.operation === "facts")
        Object.assign(row, {
          success,
          freshness: "expired",
          age_seconds: 3600,
        });
      if (row.operation === "daily")
        Object.assign(row, {
          success,
          reason: "temporary",
          circuit: "cooldown",
          freshness: "last read failed",
        });
    }
    await route.fulfill({ response, json: rows });
  });
  await page.goto("/#settings");
  const panel = page.getByRole("region", { name: "Provider readiness" });
  await expect(panel.getByText(/External access blocked/)).toBeVisible();
  await expect(panel.getByText(/prior handshake/)).toBeVisible();
  await panel.getByText("SEC · facts").click();
  await expect(panel.getByText(/Cache expired/)).toBeVisible();
  await panel.getByText("Tiingo · daily").click();
  await expect(panel.getByText(/cooldown/)).toBeVisible();
  await expect(panel.getByText(/last read failed/)).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
});
