import { navigate } from "./nav";
import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";
const url =
  process.env.BROWSER_DATABASE_URL ??
  "postgresql+psycopg://postgres:local@127.0.0.1:55439/research_browser_demo";
function run(...args: string[]) {
  if (!url.endsWith("/research_browser_demo"))
    throw Error("Use isolated browser database");
  execFileSync(".venv/bin/python", args, {
    cwd: "../../services/api",
    env: {
      ...process.env,
      MODE: "demo",
      DATABASE_URL: url,
      OBJECTS: process.env.BROWSER_OBJECTS ?? "../../.private/browser",
    },
  });
}
const cli = (...args: string[]) => run("-m", "app.cli", ...args);
test("owner journey", async ({ page }, info) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.route("**/*", (route) =>
    new URL(route.request().url()).origin === "http://127.0.0.1:8059"
      ? route.continue()
      : route.abort(),
  );
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true }).first();
  const nav = async (name: string) => navigate(page, name);
  const snap = async (name: string) => {
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: "test-results/" + info.project.name + "-" + name + ".png",
    });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
  };
  cli("reset-demo", "confirm");
  await page.goto("/");
  await expect(button("Set up your first question")).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("link", { name: "Skip to content" }),
  ).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Today" })).toBeFocused();
  await button("Set up your first question").click();
  await page.getByLabel("Research question").fill("Is demand weakening?");
  await page.getByLabel("Watchlist name").fill("Suppliers");
  await page
    .getByLabel("Primary issuer")
    .fill("Long semiconductor and systems engineering name ".repeat(3));
  await page.getByLabel("SEC CIK").fill("0");
  await snap("setup");
  await button("Create question").click();
  await expect(page.getByRole("alert")).toContainText("positive CIK");
  let lists = 0;
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().endsWith("/watchlists")) lists++;
  });
  await page.route(
    "**/v1/questions",
    (r) =>
      r.fulfill({
        status: 422,
        json: { detail: { message: "Check the question" } },
      }),
    { times: 1 },
  );
  await page.getByLabel("SEC CIK").fill("1001");
  await button("Create question").click();
  await expect(page.getByText(/Watchlist saved/)).toBeVisible();
  await expect(page.getByLabel("Research question")).toHaveValue(
    "Is demand weakening?",
  );
  await button("Create question").click();
  await expect(page.getByRole("dialog")).toHaveCount(0);
  expect(lists).toBe(1);
  await nav("Research");
  await expect(page.getByText("Is demand weakening?")).toBeVisible();
  await snap("research");
  await button("Pause").click();
  await button("Resume").click();
  await expect(page.getByText("Monitoring")).toBeVisible();
  await button("Edit").click();
  await page.getByLabel("Research question").fill("Is demand changing?");
  await button("Save question").click();
  await expect(page.getByText("Is demand changing?")).toBeVisible();
  cli("reset-demo", "confirm");
  cli("seed", "pending");
  await page.reload();
  await expect(
    page.getByText("Pending structured facts", { exact: false }).first(),
  ).toBeVisible();
  cli("seed", "verified");
  await page.reload();
  await expect(page.getByText("−10%", { exact: true }).first()).toBeVisible();
  await snap("verified");
  for (const amount of ["$90,000,000", "$100,000,000"]) {
    const source = button(amount);
    await source.click();
    await expect(
      page.getByText("RevenueFromContractWithCustomerExcludingAssessedTax"),
    ).toBeVisible();
    await snap("evidence");
    await page.keyboard.press("Escape");
    await expect(source).toBeFocused();
  }
  await nav("Today");
  await expect(page.getByText("Awaiting the first brief")).toBeVisible();
  cli("seed");
  await page.reload();
  await expect(page.getByText("+2%", { exact: true }).first()).toBeVisible();
  await expect(button("Read original brief")).toBeVisible();
  await snap("today");
  await button("Read original brief").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText("−10%", { exact: true })).toBeVisible();
  await expect(
    dialog.getByText("Revised by +12 percentage points"),
  ).toBeAttached();
  await dialog.getByText("Replacement record").click();
  await expect(page.getByText("Previous evidence")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.keyboard.press("Escape");
  await nav("Settings");
  const optIn = page.getByRole("checkbox", { name: /Email notification/ });
  await optIn.check();
  await page.getByLabel("Owner timezone").fill("America/New_York");
  await button("Save preferences").click();
  await expect(page.getByText("Preferences saved.")).toBeVisible();
  await page.reload();
  await expect(optIn).toBeChecked();
  await expect(page.getByLabel("Owner timezone")).toHaveValue(
    "America/New_York",
  );
  await optIn.uncheck();
  await page.getByLabel("Owner timezone").fill("America/Los_Angeles");
  await button("Save preferences").click();
  await expect(page.getByText("Preferences saved.")).toBeVisible();
  await button("Test channel").click();
  await expect(page.getByText(/Queued\./)).toBeVisible();
  cli("tick");
  await page.reload();
  await expect(page.getByText(/captured ·/)).toBeVisible();
  await snap("settings");
  cli("seed", "partial");
  await page.goto("/");
  await expect(page.getByText("Coverage gaps at cutoff")).toBeVisible();
  await expect(
    page.getByText("Coverage interrupted · sec:9999999901"),
  ).toBeVisible();
  await snap("partial");
  cli("seed", "recovered");
  await page.reload();
  await expect(
    page.getByText("Coverage restored · sec:9999999901"),
  ).toBeVisible();
  await expect(page.getByText("4/4 current")).toBeVisible();
  cli("seed", "quiet");
  await page.reload();
  await expect(page.getByText("No material research changes")).toBeVisible();
  await snap("quiet");
  await button("Read original brief").click();
  await dialog.getByText("Coverage at cutoff").click();
  await expect(dialog.getByText(/2026-08-06 · Split/)).toBeVisible();
  await page.keyboard.press("Escape");
  expect(errors).toEqual([]);
});
test("paper owner", async ({ page }, info) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.route("**/*", (route) =>
    new URL(route.request().url()).origin === "http://127.0.0.1:8059"
      ? route.continue()
      : route.abort(),
  );
  const snap = async (name: string) => {
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({
      path: "test-results/" + info.project.name + "-" + name + ".png",
    });
    expect(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    ).toBeTruthy();
  };
  const nav = (name: string) => navigate(page, name);
  const button = (name: string) =>
    page.getByRole("button", { name, exact: true }).first();
  cli("reset-demo", "confirm");
  await page.goto("/#decisions");
  await expect(page.getByText("No monthly evaluations yet")).toBeVisible();
  await nav("Portfolio");
  await button("Preview fictional portfolio").click();
  await button("Confirm snapshot").click();
  await expect(page.getByText("Snapshot confirmed.")).toBeVisible();
  const ticker = "FUND" + "Z".repeat(42);
  const snapshot = {
    portfolio: "Offline",
    source_revision: "one",
    currency: "USD",
    as_of: "2026-01-02T20:00:00Z",
    available: "0",
    unsettled: "100",
    universe: [ticker, "SEC", "TBL"],
    positions: [{ asset: ticker, quantity: "10" }],
    pending: [{ asset: ticker, value: "-300" }],
  };
  const upload = async (body: unknown) =>
    page.getByLabel("Import holdings JSON").setInputFiles({
      name: "offline.json",
      mimeType: "application/json",
      buffer: Buffer.from(JSON.stringify(body)),
    });
  await upload({ ...snapshot, pending: null });
  await expect(page.getByRole("alert")).toBeFocused();
  await upload(snapshot);
  await expect(page.getByText(ticker, { exact: true })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Confirm these holdings?" }),
  ).toBeFocused();
  await snap("holdings");
  await button("Confirm snapshot").click();
  await expect(
    page.getByText("Imported · context only", { exact: false }),
  ).toBeVisible();
  await nav("Experiments");
  await button("Load synthetic series").click();
  await expect(page.getByText(/Daily series available/)).toBeVisible();
  await button("Register trial").click();
  await page.getByLabel("Minimum drawdown improvement").fill("5");
  await page.getByLabel("Maximum annual growth loss").fill("1");
  await button("Freeze and queue trial").click();
  await expect(
    page.getByText(/Waiting for the local paper worker/),
  ).toBeVisible();
  cli("reset-demo", "confirm");
  cli("paper-demo");
  await page.goto("/");
  await page.reload();
  await page.getByRole("link", { name: "Compare options" }).click();
  await expect(page.getByText("Reduce CHIPS by $5,000")).toBeVisible();
  await snap("decision");
  const field = page.getByLabel("Sector target (%)");
  await field.fill("-1");
  await field.press("Tab");
  await expect(button("Preview resize")).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("alert")).toBeFocused();
  await field.fill("12");
  await button("Preview resize").click();
  await expect(page.getByText(/Your plan · 80 \/ 12 \/ 8/)).toBeVisible();
  await snap("resize");
  await button("Record resize").click();
  await expect(page.getByText(/Sector target 12%/)).toBeVisible();
  cli("paper-demo", "close");
  await nav("Portfolio");
  await page.reload();
  await page
    .getByLabel("Ledger", { exact: true })
    .selectOption("discretionary");
  await page.getByText(/Ledger events ·/).click();
  await expect(page.getByText(/fill CHIPS/)).toBeVisible();
  await snap("ledgers");
  await nav("Experiments");
  await expect(page.getByText("rejected", { exact: true })).toBeVisible();
  await page.getByLabel("Valuation session").scrollIntoViewIfNeeded();
  await snap("results");
  await button("Replay offline").click();
  await expect(page.getByText(/Replay matched/)).toBeVisible({
    timeout: 15000,
  });
  cli("reset-demo", "confirm");
  cli("paper-demo");
  await page.goto("/#decisions");
  await page.reload();
  await expect(button("Follow")).toBeVisible();
  cli("paper-demo", "correct");
  await button("Follow").click();
  await expect(page.getByText(/107 above the 101 average/)).toBeVisible();
  await expect(
    page.getByText("superseded", { exact: true }).first(),
  ).toBeVisible();
  expect(errors).toEqual([]);
});
