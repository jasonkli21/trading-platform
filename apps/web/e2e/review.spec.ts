import { navigate } from "./nav";
import { test, expect, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
function demo(step: string) {
  const url =
    process.env.BROWSER_DATABASE_URL ??
    "postgresql+psycopg://postgres:local@127.0.0.1:55439/research_browser_demo";
  if (!url.endsWith("/research_browser_demo"))
    throw Error("Use disposable browser storage");
  for (const args of [
    ["reset-demo", "confirm"],
    ["investigation-demo", step],
  ])
    execFileSync(".venv/bin/python", ["-m", "app.cli", ...args], {
      cwd: "../../services/api",
      env: {
        ...process.env,
        MODE: "demo",
        DATABASE_URL: url,
        OBJECTS: process.env.BROWSER_OBJECTS ?? "../../.private/browser",
      },
    });
}
async function snap(page: Page, name: string) {
  await page.screenshot({
    path: "test-results/" + test.info().project.name + "-" + name + ".png",
  });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
}
test.beforeEach(async ({ page }) => {
  await page.route("**/*", (route) =>
    new URL(route.request().url()).origin === "http://127.0.0.1:8059"
      ? route.continue()
      : route.abort(),
  );
});
test("weekly review and prospective discovery", async ({ page }) => {
  demo("weekly");
  await page.goto("/#reports");
  const review = page.locator(".review");
  await expect(review.getByText(/Supplier revenue revised/)).toBeVisible();
  await snap(page, "weekly");
  await review
    .getByText(/Aug 5.*evidence/)
    .last()
    .click();
  await expect(
    review
      .locator("blockquote:visible")
      .filter({ hasText: /A supply interruption delayed/ }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Research", exact: true }).click();
  const revision = review.getByLabel("Evidence revision");
  await revision.selectOption({ index: 1 });
  await expect(review.getByText("−10%", { exact: true })).toBeVisible();
  const inspect = review.getByRole("button", { name: "Inspect frozen record" });
  await inspect.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(inspect).toBeFocused();
  await navigate(page, "Discover");
  await review
    .locator("summary")
    .filter({ hasText: /LAB0 ·/ })
    .click();
  await snap(page, "queue");
  await review.getByRole("button", { name: "Add to watchlist" }).click();
  await review.getByRole("button", { name: "Cancel" }).click();
  await review.getByRole("button", { name: "Add to watchlist" }).click();
  const add = review.getByRole("button", { name: "Confirm addition" });
  await add.focus();
  await page.keyboard.press("Enter");
  await expect(review.getByText(/Added prospectively/)).toBeVisible();
  await navigate(page, "Settings");
  await expect(review.getByText(/0 fixture reservations/)).toBeVisible();
  await navigate(page, "Paper trading");
  await expect(review.getByText(/Cash mismatch/)).toBeVisible();
  await expect(review.getByText(/observed vs model/)).toContainText("-$52");
  await snap(page, "bridge");
});
test("manual activity, stale preview and fee correction", async ({ page }) => {
  demo("missing");
  await page.goto("/#paper");
  const review = page.locator(".review");
  const button = (name: string) =>
    review.getByRole("button", { name, exact: true });
  async function load(name: string) {
    const file = await page.request.get("/v1/fills/examples/" + name);
    await review.getByLabel("Activity CSV").setInputFiles({
      name: name + ".csv",
      mimeType: "text/csv",
      buffer: await file.body(),
    });
    await button("Preview activity").click();
    await expect(button("Confirm activity")).toBeVisible();
  }
  await load("complete");
  await button("Tape/F1 · Lab-10").click();
  await expect(review.getByText("Matched · Lab-10")).toBeVisible();
  await button("Confirm activity").click();
  await expect(review.getByRole("alert")).toContainText("Changed elsewhere");
  await page.reload();
  await button("Enter one event").click();
  await button("Preview activity").click();
  await button("Confirm activity").click();
  await expect(review.getByText(/Activity confirmed/)).toBeVisible();
  await button("Use CSV").click();
  await load("complete");
  await button("Confirm activity").click();
  await expect(review.getByText("Tape/C1 · cancel 4 FABX")).toBeVisible();
  await button("Tape/F2 · Lab-10").click();
  await expect(review.getByText(/observed vs model/)).toContainText("-$52");
  await load("correction");
  await button("Confirm activity").click();
  await expect(review.getByText(/Closing cash differs/)).toBeVisible();
  await load("restore");
  await button("Confirm activity").click();
  await button("Tape/F4 · Lab-10").click();
  await expect(review.getByText(/observed vs model/)).toContainText("-$52");
  await snap(page, "matched");
});

test("weekly corrections point both ways", async ({ page }) => {
  demo("restored");
  await page.goto("/#reports");
  const review = page.locator(".review");
  await review.getByRole("button", { name: "Open original issue" }).click();
  await expect(
    review.getByLabel("Weekly issue").locator("option:checked"),
  ).toContainText("Original");
  await review.getByRole("button", { name: "Read latest correction" }).click();
  await expect(
    review.getByLabel("Weekly issue").locator("option:checked"),
  ).toContainText("Correction 2");
  await snap(page, "addendum");
});
