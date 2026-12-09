import { bindings, defineConfig, defineWorker, exports } from "cf/config";
import * as entrypoint from "./src/index" with { type: "cf-worker" };

const worker = defineWorker({
  name: "study-discipline-bot",
  compatibilityDate: "2026-12-09",
  compatibilityFlags: ["nodejs_compat"],
  entrypoint,
  workersDev: true,
  observability: {
    enabled: true,
    logs: {
      enabled: true,
      headSamplingRate: 1,
    },
    traces: {
      enabled: true,
      headSamplingRate: 0.1,
    },
  },
  exports: {
    PomodoroTimer: exports.durableObject({
      storage: "sqlite",
    }),
  },
  env: {
    GITHUB_OWNER: bindings.text("shahzodbekavazxonov"),
    GITHUB_REPO: bindings.text("StudyDiscipline"),
    TELEGRAM_BOT_TOKEN: bindings.secret(),
    TELEGRAM_CHAT_ID: bindings.secret(),
    WEBHOOK_SECRET: bindings.secret(),
    GITHUB_TOKEN: bindings.secret(),
    GEMINI_API_KEY: bindings.secret(),
  },
});

export default defineConfig({
  worker,
});
