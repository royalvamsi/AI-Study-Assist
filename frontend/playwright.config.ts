import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 60000,
  use: {
    baseURL: process.env.PREVIEW || "http://127.0.0.1:5194",
    channel: process.env.BROWSER_CHANNEL || undefined,
    ignoreHTTPSErrors: process.env.PREVIEW === "https://127.0.0.1:8443",
    reducedMotion: "reduce",
  },
  webServer: process.env.PREVIEW ? undefined : [
    {
      command:
        (process.env.TEST_PYTHON || "python") +
        " -m uvicorn main:app --app-dir ../backend --port 8173",
      url: "http://127.0.0.1:8173/api/health",
      env: {
        DATABASE_URL: "sqlite:///browser-test.db",
        GROQ_API_KEY: "",
        HYBRID: "0",
      },
    },
    {
      env: { DEV_API: "http://127.0.0.1:8173" },
      command: "npm run preview -- --port 5194 --host 127.0.0.1 --strictPort",
      url: "http://127.0.0.1:5194",
    },
  ],
});
