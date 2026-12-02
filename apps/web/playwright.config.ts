import { fileURLToPath } from "node:url";
import { defineConfig } from "@playwright/test";

const apiUrl = "http://127.0.0.1:8100";
const webUrl = "http://127.0.0.1:3100";

export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: webUrl, channel: process.env.PLAYWRIGHT_CHROMIUM_CHANNEL },
  webServer: [
    {
      command: "uv run --locked --no-sync uvicorn docutranslate.main:app --host 127.0.0.1 --port 8100",
      cwd: fileURLToPath(new URL("../api/", import.meta.url)),
      url: `${apiUrl}/api/v1/health`,
    },
    {
      command: "pnpm start --port 3100",
      env: { DOCUTRANSLATE_API_URL: apiUrl },
      url: webUrl,
    },
  ],
});
