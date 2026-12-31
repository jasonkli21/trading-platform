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
