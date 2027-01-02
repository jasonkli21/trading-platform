import { test, expect } from "@playwright/test";
import { execFileSync } from "node:child_process";

test("register, replay and fork a frozen strategy", async ({ page }, info) => {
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
  test.setTimeout(150000);
  const params = {
    day: "2025-12-31",
    cutoff: "2026-01-02T15:00:00Z",
    mode: "reconstructed",
  };
  const { version } = await (
    await page.request.get("/v1/history", { params })
  ).json();
  async function freeze(cutoff: string, key: string) {
    const res = await page.request.post("/v1/history", {
      data: { ...params, cutoff },
      headers: {
        "X-Research": "1",
        "Idempotency-Key": key,
        "If-Match": String(version),
      },
    });
    expect(res.ok()).toBeTruthy();
  }
  await freeze(params.cutoff, "start");
  await page.goto("/#experiments");
  const panel = page.locator(".strategies");
  const button = (name: string) =>
    panel.getByRole("button", { name, exact: true });
  await panel.locator("summary").first().focus();
  await page.keyboard.press("Enter");
  await panel.getByLabel("Knowledge").selectOption("observed");
  await panel.getByLabel(/Validate 20/).uncheck();
  await button("Preview protocol").click();
  await expect(button("Confirm study")).toBeVisible({ timeout: 15000 });
  await freeze("2026-01-03T00:00:00Z", "second");
  await button("Confirm study").click();
  await expect(panel.getByText(/Changed elsewhere/)).toBeVisible({
    timeout: 15000,
  });
  await button("Preview protocol").click();
  await button("Confirm study").click({ timeout: 15000 });
  await button("Run study").click({ timeout: 15000 });
  await expect(panel.getByText(/no local confirmation/).first()).toBeVisible({
    timeout: 30000,
  });
  const blocked = panel
    .locator("summary")
    .filter({ hasText: /blocked.*no local confirmation/ })
    .first();
  await blocked.click();
  await expect(blocked.locator("..").getByText(/Ready /)).toBeVisible();
  await button("Verify replay").click();
  await expect(panel.getByText(/Reproduced from/)).toBeVisible({
    timeout: 30000,
  });
  await button("Fork version").click();
  await panel.getByLabel("Knowledge").selectOption("reconstructed");
  await button("Preview protocol").click();
  await button("Confirm study").click({ timeout: 15000 });
  await button("Run study").click({ timeout: 15000 });
  await expect(panel.getByText(/Cost and delay/)).toBeVisible({
    timeout: 30000,
  });
  await page.reload();
  await expect(panel.locator("summary").first()).toBeVisible();
  await expect(panel.getByText(/Cost and delay/)).toBeVisible();
  await panel
    .locator("summary")
    .filter({ hasText: /2022-12-30 · filled/ })
    .first()
    .click();
  await expect(panel.getByText(/Closing equity/).first()).toBeVisible();
  await button("Compare with equal").click();
  await expect(panel.getByText(/Comparison fills and mark/)).toBeVisible();
  const link = panel.getByRole("link", {
    name: "Open frozen evidence for 2022-12-30",
  });
  const evidenceResponse = await page.request.get(
    (await link.getAttribute("href"))!,
  );
  expect(evidenceResponse.ok()).toBeTruthy();
  const proof = await evidenceResponse.json();
  expect(proof.origin).toBe("synthetic");
  expect(proof.evidence.day).toBe("2022-12-30");
  expect(proof.snapshot).toMatch(/^[a-f0-9]{64}$/);
  expect(proof.evidence.members.CHIP.last).toBeTruthy();
  await page.screenshot({
    path: "test-results/" + info.project.name + "-strategy.png",
    fullPage: true,
  });
  await panel.getByLabel("Evidence").selectOption("values");
  await expect(panel.getByText(/USD at close/)).toBeVisible();
  await panel.getByText("Record a conclusion").click();
  await panel.getByLabel("Reason").fill("Insufficient matched coverage");
  await button("Mark rejected").click();
  await expect(panel.getByText(/completed · rejected/)).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth,
    ),
  ).toBeTruthy();
});
