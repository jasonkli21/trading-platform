import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
function cli(...args: string[]) {
  const url =
    process.env.BROWSER_DATABASE_URL ??
    "postgresql+psycopg://postgres:local@127.0.0.1:55439/research_browser_demo";
  if (!url.endsWith("/research_browser_demo"))
    throw Error("Disposable browser only");
  execFileSync(".venv/bin/python", ["-m", ...args], {
    cwd: "../../services/api",
    env: {
      ...process.env,
      MODE: "demo",
      DATABASE_URL: url,
      OBJECTS: process.env.BROWSER_OBJECTS ?? "../../.private/browser",
    },
  });
}
test.beforeEach(async ({ page, baseURL }) => {
  await page.route("**/*", (r) =>
    new URL(r.request().url()).origin === baseURL ? r.continue() : r.abort(),
  );
  cli("app.cli", "reset-demo", "confirm");
});
test("compare, review and reopen Practice", async ({ page }) => {
  test.setTimeout(120000);
  cli("app.cli", "investigation-demo");
  cli("app.analysts.cli", "demo");
  cli("app.cli", "paper-demo");
  cli("app.recommendations.cli", "open");
  await page.goto("/#decisions");
  const area = page.locator(".recommendation");
  await expect(area).toContainText("Reduce CHIPS from 20% to 10%");
  await expect(area).toContainText("28% semiconductor");
  await expect(area).toContainText("Insufficient strategy evidence");
  await expect(area).toContainText("Deadline");
  await page.screenshot({ path: test.info().outputPath("decision.png") });
  await area.getByText("Meridian Silicon · later context only").click();
  await expect(area).toContainText("+2.00%");
  await area.getByText("Open verified sources", { exact: false }).click();
  await expect(
    page.getByRole("region", { name: "Research companion" }),
  ).toContainText("+2.00%");
  await page.goBack();
  await area.getByText("Explore portfolio").click();
  await area
    .locator("summary")
    .filter({ hasText: "$14,000.00 in semiconductors" })
    .first()
    .click();
  await expect(area).toContainText("$7,200.00");
  await area.getByLabel("Resize CHIPS").fill("13");
  await area.getByText("Update comparison").click();
  await expect(area).toContainText("$10,500.00");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBeTruthy();
  await area.getByText("Review decision").click();
  // Both screens have a compare button. Wait for the Decisions-only selector
  // before sending a keyboard event after the hash change.
  await expect(area.getByLabel("Paper response")).toBeVisible();
  await area.getByText("Update comparison").focus();
  await expect(area.getByText("Update comparison")).toBeFocused();
  await page.keyboard.press("Enter");
  await area.getByLabel("Private reason").fill("Fictional sizing");
  await area.getByText("Confirm paper resize").click();
  await expect(area).toContainText("Recorded resize", { timeout: 10000 });
  await page.reload();
  await expect(area).toContainText("Fictional sizing");
});
test("a correction freezes the preview", async ({ page }) => {
  cli("app.cli", "paper-demo");
  cli("app.recommendations.cli", "generate");
  await page.goto("/#decisions");
  await page.getByText("Update comparison").click();
  const button = page.getByText("Confirm paper resize");
  await expect(button).toBeEnabled();
  cli("app.cli", "paper-demo", "correct");
  cli("app.recommendations.cli", "generate");
  await page.evaluate(() => window.dispatchEvent(new Event("focus")));
  await expect(button).toBeDisabled();
  await page.reload();
  await expect(page.locator(".recommendation")).toContainText(
    "Hold CHIPS at 20%",
  );
  await page.getByText("Earlier explanation").click();
  await expect(page).toHaveURL(/\?explanation=\d+#decisions$/);
  await page.reload();
  await expect(page.locator(".recommendation")).toContainText(
    "Historical explanation",
  );
  await expect(
    page.locator(".recommendation").getByRole("heading", { level: 2 }).first(),
  ).toHaveText("Original plan · reduce CHIPS from 20% to 10%");
  await page.goto("/?explanation=99999999#decisions");
  await expect(page.getByRole("alert").first()).toContainText(
    "Resource unavailable",
  );
});
test("observe the matched sale and the corrected statement", async ({
  page,
}) => {
  test.setTimeout(120000);
  cli("app.cli", "investigation-demo");
  cli("app.analysts.cli", "demo");
  cli("app.cli", "paper-demo");
  cli("app.recommendations.cli", "open");
  await page.goto("/#decisions");
  const area = page.locator(".recommendation");
  await area.getByText("Update comparison").click();
  await area.getByLabel("Private reason").fill("Fictional matched resize");
  await area.getByText("Confirm paper resize").click();
  await expect(area).toContainText("Recorded resize");
  cli("app.recommendations.cli", "require-resize");
  cli("app.cli", "investigation-demo", "catchup");
  cli("app.recommendations.cli", "match");
  await page.reload();
  await expect(area).toContainText("Fictional matched resize");
  await expect(area).toContainText("Matched close · $49,800.00", {
    timeout: 15000,
  });
  await expect(area).toContainText("No bill purchase was observed");
  await expect(area).toContainText("-39.020408 shares");
  await area.getByText("Reconciliation history").click();
  await expect(area).toContainText("$49,760.00");
  await expect(area.getByText("Confirm paper resize")).toHaveCount(0);
});

test("a lost response and double click leave one receipt", async ({ page }) => {
  cli("app.cli", "paper-demo");
  cli("app.recommendations.cli", "generate");
  await page.goto("/#decisions");
  const area = page.locator(".recommendation");
  await area.getByText("Update comparison").click();
  await area.getByLabel("Private reason").fill("Local receipt marker");
  let commits = 0;
  await page.route("**/v1/recommendations/*/review", async (route) => {
    const sent = await route.fetch();
    expect(sent.ok()).toBeTruthy();
    commits++;
    await route.abort("failed");
  });
  await area.getByText("Confirm paper resize").dblclick();
  await expect(area.getByRole("alert")).toBeVisible();
  await page.reload();
  await expect(
    area.getByRole("heading", { name: /Recorded resize/ }),
  ).toHaveCount(1);
  await expect(area).toContainText("Local receipt marker");
  expect(commits).toBe(1);
  expect(page.url()).not.toContain("marker");
  expect(JSON.stringify(await page.context().storageState())).not.toContain(
    "Local receipt marker",
  );
  expect(
    await page.evaluate(() => JSON.stringify(sessionStorage)),
  ).not.toContain("Local receipt marker");
});
