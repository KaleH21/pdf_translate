import { fileURLToPath } from "node:url";
import { defineConfig } from "@playwright/test";

const apiUrl = "http://127.0.0.1:8100";
const webUrl = "http://127.0.0.1:3100";
const realModel = process.env.DOCUTRANSLATE_E2E_REAL_MODEL === "1";
const localOnlyProxy = "http://127.0.0.1:1";

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  use: {
    baseURL: webUrl,
    channel: process.env.PLAYWRIGHT_CHROMIUM_CHANNEL,
    proxy: realModel ? { server: localOnlyProxy, bypass: "127.0.0.1,localhost" } : undefined,
  },
  webServer: [
    {
      command: "uv run --locked --no-sync python -m tests.browser_server",
      cwd: fileURLToPath(new URL("../api/", import.meta.url)),
      url: `${apiUrl}/api/v1/health`,
      env: realModel ? { UV_OFFLINE: "1" } : undefined,
    },
    {
      command: "pnpm start --port 3100",
      env: {
        DOCUTRANSLATE_API_URL: apiUrl,
        ...(realModel ? {
          NODE_USE_ENV_PROXY: "1",
          HTTP_PROXY: localOnlyProxy,
          HTTPS_PROXY: localOnlyProxy,
          NO_PROXY: "127.0.0.1,localhost",
        } : {}),
      },
      url: webUrl,
    },
  ],
});
