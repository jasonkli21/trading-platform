import { test, expect, type Page } from "@playwright/test";
import { execFileSync } from "node:child_process";
function stage(step: string) {
  const url =
    process.env.BROWSER_DATABASE_URL ??
    "postgresql+psycopg://postgres:local@127.0.0.1:55439/research_browser_demo";
  if (!url.endsWith("/research_browser_demo"))
    throw Error("Use disposable browser storage");
  for (const args of step === "opening"
    ? [
        ["reset-demo", "confirm"],
        ["stream-demo", step],
      ]
    : [
        [
          ["amending", "corrected"].includes(step) ? "seed" : "stream-demo",
          step,
        ],
      ]) {
    const command =
      step === "pair"
        ? [
            "-c",
            `
from app.core import Settings, database
from app.stream.journal import Collector, control, transaction
from app.stream.fixtures import frame, wire, clock
from app.stream.delivery import drain
s = Settings.load("stream-demo")
engine = database(s)
collector = Collector(engine,s)
with transaction(engine,s,False) as db:
    c = control(db)
    collector.token = (c["run"], c["generation"])
    collector.symbols = c["symbols"]
collector.receive(frame(wire(6,98), wire(6,97,"LAB0")), clock(6))
drain(engine,s)
`,
          ]
        : ["-m", "app.cli", ...args];
    execFileSync(".venv/bin/python", command, {
      cwd: "../../services/api",
      env: {
        ...process.env,
        MODE: "demo",
        DATABASE_URL: url,
        OBJECTS: process.env.BROWSER_OBJECTS ?? "../../.private/browser",
      },
    });
  }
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
test("foreground receipt, correction and local controls", async ({
  page,
  context,
}) => {
  const outbound: string[] = [];
  await context.route("**/*", (route) => {
    if (new URL(route.request().url()).origin !== "http://127.0.0.1:8059") {
      outbound.push("external");
      return route.abort();
    }
    return route.continue();
  });
  stage("opening");
  await page.goto("/#settings");
  const card = page.locator(".signal.card");
  const quiet = card.getByLabel("Quiet hours");
  await expect(quiet).toBeChecked();
  await quiet.uncheck();
  await card.getByLabel("Immediate channel").selectOption("foreground");
  await card.getByText("Test local capture").click();
  await expect(card.getByText(/Captured locally/)).toBeVisible();
  await card.getByText("Save alerts").click();
  await expect(card.getByText("Policy 2 active")).toBeVisible();
  await snap(page, "alerts");
  await page.getByRole("link", { name: "Today", exact: true }).first().click();
  await expect(card.getByText("Alert history")).toBeVisible();
  stage("crossing");
  const toast = page.locator(".signal-toast");
  await expect(toast).toContainText("−2%");
  const observed = await page.evaluate(() => Date.now());
  const list = await (await page.request.get("/v1/alerts")).json();
  expect(list.items).toHaveLength(1);
  console.log(
    "Visible banner observed within ms",
    observed - Date.parse(list.items[0].received),
  );
  await toast.getByText(/FABX/).click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.locator("tbody tr")).toHaveCount(6);
  await dialog.getByText("Mark read").click();
  await expect(dialog.getByRole("status")).toHaveText("read");
  await page.keyboard.press("Escape");
  await page.reload();
  await expect(card.getByText(/accepted/)).toBeVisible();
  await expect(toast).toHaveCount(0);
  stage("correction");
  await expect(toast).toContainText("Withdrawn");
  await toast.getByText("Hide").click();
  await page
    .getByRole("link", { name: "Research", exact: true })
    .first()
    .click();
  await expect(
    card.getByRole("heading", { name: "Alert evidence" }),
  ).toBeVisible();
  const revised = card.getByRole("button", { name: /Withdrawn/ });
  await revised.press("Enter");
  await expect(dialog).toBeVisible();
  await dialog.getByText("Earlier version").click();
  await expect(dialog.getByText(/98 \/ 100/)).toBeVisible();
  await dialog.getByText("Open correction").click();
  await expect(dialog.getByText(/99.5 \/ 100/)).toBeVisible();
  await snap(page, "withdrawal");
  await dialog.getByText("Dismiss").click();
  await expect(dialog.getByRole("status")).toHaveText("dismissed");
  await page.keyboard.press("Escape");
  await expect(revised).toBeFocused();
  await page
    .getByRole("link", { name: "Settings", exact: true })
    .first()
    .click();
  await expect(card.getByText("Save alerts")).toBeVisible();
  const pref = await (await page.request.get("/v1/alert-preferences")).json();
  await page.request.put("/v1/alert-preferences", {
    headers: {
      "X-Research": "1",
      "If-Match": String(pref.rev),
      "Idempotency-Key": "stale",
    },
    data: { ...pref.spec, channel: "inbox" },
  });
  await card.getByText("Save alerts").click();
  await expect(card.getByRole("alert")).toContainText("Changed elsewhere");
  await card.getByText("Stop immediately").click();
  await expect(
    card.getByText("Interruptions stopped", { exact: true }),
  ).toBeVisible();
  expect(outbound).toEqual([]);
});

test("offline recovery and suppressed history", async ({ page, context }) => {
  stage("opening");
  await page.goto("/");
  const card = page.locator(".signal.card");
  await expect(card.getByText("Alert history")).toBeVisible();
  await context.setOffline(true);
  await expect(card.getByRole("alert")).toContainText("Offline");
  stage("disconnected");
  await context.setOffline(false);
  await expect(card.getByText("Disconnected", { exact: true })).toBeVisible();
  stage("denied");
  await expect(card.getByText(/recent history denied/)).toBeVisible();
  stage("recovered");
  await card.getByLabel("Filter alerts").selectOption("Suppressed");
  await expect(card.getByText(/historical/)).toHaveCount(2);
  await card.getByLabel("Filter alerts").selectOption("Expired");
  await expect(card.getByText(/historical/)).toHaveCount(2);
  await expect(page.locator(".signal-toast")).toHaveCount(0);
  await snap(page, "recovered");
});

test("slow reader skips a stale banner and can inspect a filing", async ({
  page,
}) => {
  stage("opening");
  await page.goto("/#settings");
  const card = page.locator(".signal.card");
  await card.getByLabel("Quiet hours").uncheck();
  await card.getByLabel("Immediate channel").selectOption("foreground");
  await card.getByText("Save alerts").click();
  await expect(card.getByText("Policy 2 active")).toBeVisible();
  await page.goto("/");
  await expect(card.getByText("Alert history")).toBeVisible();
  // History can refresh while the duplicate frame is still being projected.
  // Wait for the actual delayed detail and a subsequent poll before checking UI.
  const detail = page.waitForResponse(/\/alerts\/\d+$/, { timeout: 12000 });
  let delayed = false;
  await page.route(/\/alerts\/\d+$/, async (route) => {
    if (!delayed) {
      delayed = true;
      await new Promise((resolve) => setTimeout(resolve, 5400));
    }
    return route.continue();
  });
  stage("crossing");
  await expect(card.getByText(/Five-minute move/)).toBeVisible({
    timeout: 12000,
  });
  await detail;
  await page.waitForResponse(/\/alerts\/stream\?/, { timeout: 6000 });
  expect(delayed).toBeTruthy();
  const history = await (await page.request.get("/v1/alerts")).json();
  expect(history.items[0].attempts).toHaveLength(0);
  await expect(page.locator(".signal-toast")).toHaveCount(0);
  stage("amending");
  stage("filing");
  await expect(card.getByText(/Filing facts pending/)).toBeVisible();
  stage("corrected");
  stage("filing");
  const banner = page.locator(".signal-toast");
  await banner.getByText("Revenue direction reversed").click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.getByText(/12 percentage points/)).toBeVisible();
  await dialog.getByText("102,000,000").click();
  await expect(page.getByRole("dialog").last()).toContainText("Source record");
});

test("returning to a visible tab silently resets an in-flight poll", async ({
  page,
}) => {
  stage("opening");
  await page.goto("/#settings");
  const card = page.locator(".signal.card");
  await card.getByLabel("Quiet hours").uncheck();
  await card.getByLabel("Immediate channel").selectOption("foreground");
  await card.getByText("Save alerts").click();
  await expect(card.getByText("Policy 2 active")).toBeVisible();
  await page.goto("/");
  await expect(card.getByText("Alert history")).toBeVisible();
  let held = false;
  await page.route("**/v1/alerts/stream?*", async (route) => {
    const response = await route.fetch();
    if (!held) {
      held = true;
      await page.evaluate(() => {
        Object.defineProperty(document, "hidden", {
          configurable: true,
          value: true,
        });
        document.dispatchEvent(new Event("visibilitychange"));
      });
      stage("crossing");
      await page.evaluate(() => {
        Object.defineProperty(document, "hidden", {
          configurable: true,
          value: false,
        });
        document.dispatchEvent(new Event("visibilitychange"));
      });
    }
    await route.fulfill({ response });
  });
  await expect(card.getByText(/Five-minute move/)).toBeVisible({
    timeout: 12000,
  });
  expect(held).toBeTruthy();
  await expect(page.locator(".signal-toast")).toHaveCount(0);
  const alerts = await (await page.request.get("/v1/alerts")).json();
  expect(alerts.items[0].attempts).toHaveLength(0);
});

test("simultaneous foreground crossings remain individually accessible", async ({
  page,
}) => {
  stage("opening");
  await page.goto("/#settings");
  const card = page.locator(".signal.card");
  await card.getByLabel("Quiet hours").uncheck();
  await card.getByLabel("LAB0").check();
  await card.getByLabel("Immediate channel").selectOption("foreground");
  await card.getByText("Save alerts").click();
  await expect(card.getByText("Policy 2 active")).toBeVisible();
  await page.goto("/");
  await expect(card.getByText("Alert history")).toBeVisible();
  stage("pair");
  const toast = page.locator(".signal-toast");
  await expect(
    toast.getByRole("button", { name: /Five-minute move/ }),
  ).toHaveCount(2);
  await toast.getByText(/LAB0/).click();
  await expect(page.getByRole("dialog")).toContainText("LAB0");
  await page.keyboard.press("Escape");
  await expect(toast.getByText(/FABX/)).toBeVisible();
  await expect(toast.getByText(/LAB0/)).toHaveCount(0);
});
