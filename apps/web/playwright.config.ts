import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "e2e",
  workers: 1,
  timeout: 65000,
  use: {
    baseURL: "http://127.0.0.1:8059",
    channel: process.env.CHROME ? "chrome" : undefined,
  },
  projects: [
    { name: "desktop", use: { viewport: { width: 1360, height: 960 } } },
    {
      name: "mobile",
      use: {
        viewport: { width: 390, height: 844 },
        isMobile: true,
        hasTouch: true,
      },
    },
  ],
  webServer: {
    command:
      "cd ../../services/api && .venv/bin/alembic upgrade head && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8059 --no-proxy-headers --no-access-log",
    url: "http://127.0.0.1:8059",
    env: {
      MODE: "demo",
      DATABASE_URL:
        process.env.BROWSER_DATABASE_URL ??
        "postgresql+psycopg://postgres:local@127.0.0.1:55439/research_browser_demo",
      OBJECTS: process.env.BROWSER_OBJECTS ?? "../../.private/browser",
    },
  },
});
