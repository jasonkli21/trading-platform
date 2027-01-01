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
test.beforeEach(async ({ page }) => {
  await page.route("**/*", (r) =>
    new URL(r.request().url()).origin === "http://127.0.0.1:8059"
      ? r.continue()
      : r.abort(),
  );
  cli("app.cli", "reset-demo", "confirm");
});
test("follow a correction and recover a local run", async ({ page }) => {
  cli("app.cli", "investigation-demo", "weekly");
  cli("app.analysts.cli", "demo", "--recorded");
  await page.goto("/#research");
  const panel = page.getByRole("region", { name: "Research companion" });
  const original = panel.getByRole("button", { name: /Original/ });
  await original.click();
  await expect(panel.locator("h2")).toContainText("-10.00%");
  await panel
    .getByText(/Revision 2 · local/)
    .nth(0)
    .click();
  await expect(panel.locator("h2")).toContainText("+2.00%");
  const field = panel
    .getByText("Meridian Silicon · 2026", { exact: true })
    .first();
  await field.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toContainText("102,000,000 USD");
  await page.keyboard.press("Escape");
  await expect(field).toBeFocused();
  await page.reload();
  await expect(panel.locator("h2")).toContainText("+2.00%");
  await panel
    .getByText(/Revision 2 · simulation/)
    .nth(0)
    .click();
  await expect(panel.locator("h2")).toContainText("Cause unresolved");
  await expect(panel).toContainText("Next review");
  const customer = panel
    .getByRole("button", { name: "customer", exact: true })
    .first();
  await customer.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toContainText(
    "No supply interruption delayed shipments.",
  );
  await expect(page.getByRole("dialog")).toContainText("characters 3–44");
  await page.keyboard.press("Escape");
  await expect(customer).toBeFocused();
  await panel
    .getByText(/Revision 2 · simulation/)
    .nth(1)
    .click();
  await expect(panel).toContainText("Cached recording");
  await panel
    .getByText(/Revision 2 · fallback/)
    .nth(0)
    .click();
  await expect(panel).toContainText("unsupported");
  await original.click();
  const previous = (
    await (await page.request.get("/v1/analysts")).json()
  ).boundaries.at(-1);
  // Persist the queue command and lose its response before the browser receives it.
  await page.route(
    "**/v1/analysts",
    async (route) => {
      const result = await route.fetch();
      expect(result.ok()).toBeTruthy();
      await route.abort();
    },
    { times: 1 },
  );
  await panel.getByText("Confirm analysis").click();
  await expect(panel.getByText("Cancel analysis")).toBeVisible();
  const stale = await page.request.post("/v1/analysts", {
    headers: {
      "If-Match": previous.preview,
      "Idempotency-Key": "stale",
      "X-Research": "1",
    },
    data: { id: previous.revision, action: "queue", mode: "off" },
  });
  expect(stale.status()).toBe(409);
  await page.reload();
  await panel.getByText("Cancel analysis").click();
  await expect(panel.locator("span[role=status]")).toContainText("Cancelled");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  await page.goto("/?note=2147483647#research");
  await expect(panel.getByRole("alert")).toContainText("Unknown analysis");
});
test("inspect the frozen comparison", async ({ page }) => {
  test.setTimeout(360000);
  cli("app.history.cli", "demo");
  cli("app.strategies.cli", "demo");
  cli("app.analysts.cli", "demo");
  await page.goto("/#experiments");
  const panel = page.getByRole("region", { name: "Research companion" });
  await expect(panel).toContainText("stays sealed", { timeout: 30000 });
  await panel.getByText("equal · +0.985 pp").click();
  await expect(page.getByRole("dialog")).toContainText("0.984945");
  await page.keyboard.press("Escape");
  await panel.getByText(/Blocked decision ·/).click();
  await panel.getByText("Inspect coverage").click();
  await expect(page.getByRole("dialog")).toContainText("37b4e1", {
    timeout: 20000,
  });
  await page.keyboard.press("Escape");
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
});
