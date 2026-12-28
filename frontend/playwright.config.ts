/**
 * Browser end-to-end tests against the real FastAPI backend (sample provider, no API keys) and a
 * production build of the frontend. A throwaway SQLite database enables client collaboration.
 */
import { tmpdir } from "node:os";
import { join } from "node:path";

import { defineConfig, devices } from "@playwright/test";

const API_PORT = 8765;
const WEB_PORT = 4173;
const db = join(tmpdir(), `briefready-e2e-${Date.now()}.db`).replaceAll("\\", "/");
const python = process.env.PYTHON ?? "python";

export default defineConfig({
  testDir: "e2e",
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  timeout: 60_000,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://localhost:${WEB_PORT}`,
    trace: "retain-on-failure",
    // Locally use the installed Edge; CI installs Playwright's Chromium.
    channel: process.env.CI ? undefined : "msedge",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"], channel: process.env.CI ? undefined : "msedge" } }],
  webServer: [
    {
      command: `${python} -m uvicorn app.main:app --port ${API_PORT}`,
      cwd: "../backend",
      url: `http://localhost:${API_PORT}/health/live`,
      reuseExistingServer: false,
      timeout: 60_000,
      env: {
        GEMINI_API_KEY: "",
        OPENAI_API_KEY: "",
        DATABASE_URL: `sqlite:///${db}`,
        CORS_ORIGINS: `http://localhost:${WEB_PORT}`,
        RATE_LIMIT_PER_MINUTE: "1000",
        RATE_LIMIT_PER_DAY: "10000",
        COLLAB_RATE_PER_MINUTE: "1000",
      },
    },
    {
      command: `npm run build && npx vite preview --port ${WEB_PORT} --strictPort`,
      url: `http://localhost:${WEB_PORT}`,
      reuseExistingServer: false,
      timeout: 180_000,
      env: { VITE_API_BASE_URL: `http://localhost:${API_PORT}` },
    },
  ],
});
