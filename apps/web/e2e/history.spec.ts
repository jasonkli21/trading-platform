import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";

test("compare fictional releases and freeze a daily triple", async ({
  page,
}, info) => {
  const url =
    process.env.BROWSER_DATABASE_URL ??
    "postgresql+psycopg://postgres:local@127.0.0.1:55439/research_browser_demo";
  if (!url.endsWith("/research_browser_demo"))
    throw Error("Isolated browser only");
  function cli(...args: string[]) {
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
  cli("app.cli", "reset-demo", "confirm");
  cli("app.history.cli", "sync");
  await page.route("**/*", (r) =>
    new URL(r.request().url()).origin === "http://127.0.0.1:8059"
      ? r.continue()
      : r.abort(),
  );
  await page.goto("/#research");
  const panel = page.locator(".history");
  const button = (name: string) =>
    panel.getByRole("button", { name, exact: true });
  await panel.locator("summary").first().focus();
  await page.keyboard.press("Enter");
  await expect(
    panel.getByRole("heading", { name: "Sales YoY -10%" }),
  ).toBeVisible();
  await button("Pin for comparison").click();
  await button("Pending").click();
  await expect(
    panel.getByRole("paragraph").filter({ hasText: "amendment pending" }),
  ).toBeVisible();
  await button("Amended").click();
  await expect(
    panel.getByRole("heading", { name: "Sales YoY 2%" }),
  ).toBeVisible();
  await expect(panel.getByText(/Pinned NOVA/)).toBeVisible();
  await panel.getByText("Dated inputs and revisions").click();
  await panel
    .getByText(/NOVA · filing/)
    .first()
    .click();
  await expect(
    panel.locator("dd:visible").filter({ hasText: /report.htm/ }),
  ).toBeVisible();
  await page.screenshot({
    path: "test-results/" + info.project.name + "-history.png",
    fullPage: true,
  });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
  await button("Freeze snapshot").click();
  await button("Preview paper dataset").click();
  await expect(panel.getByText(/WORLD \/ CHIP \/ BILL/)).toBeVisible();
  await button("Inspect frozen snapshot").click();
  await expect(panel.getByText(/Frozen · reconstructed/)).toBeVisible();
  await expect(panel.getByRole("heading", { name: "Sales YoY 2%" })).toBeVisible();
  await button("Return to current history").click();
  await expect(button("Freeze snapshot")).toBeVisible();
  cli("app.cli", "reset-demo", "confirm");
});
