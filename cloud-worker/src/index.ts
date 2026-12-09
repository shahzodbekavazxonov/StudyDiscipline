import { DurableObject } from "cloudflare:workers";
import roadmapRaw from "../../tracker/roadmap.json";

interface LessonItem {
  start_day: number;
  end_day: number;
  track?: string;
  stage: string;
  week: string;
  theory: string;
  practice: string;
}

interface RoadmapData {
  title: string;
  total_days: number;
  daily_hours: string;
  golden_rules: string[];
  lessons: LessonItem[];
}

interface CompletedEntry {
  day: number;
  date: string;
  files: string[];
}

interface ProgressData {
  student_name: string;
  started_date: string;
  current_day: number;
  streak: number;
  longest_streak: number;
  last_completed_date: string;
  streak_freezes?: number;
  frozen_dates?: string[];
  focus_sessions_completed?: number;
  total_focus_minutes?: number;
  specialization_track?: string;
  completed_days: CompletedEntry[];
}

interface CloudOverlay {
  extraFocusMinutes: number;
  extraFocusSessions: number;
  frozenDates: string[];
}

interface TelegramUpdate {
  update_id: number;
  message?: {
    message_id: number;
    text?: string;
    chat?: {
      id: number | string;
      first_name?: string;
    };
  };
}

const ROADMAP = roadmapRaw as RoadmapData;

const STAGES_META = [
  { num: 1, name: "1-bosqich: Python va Matematik Poydevor", start: 1, end: 30 },
  { num: 2, name: "2-bosqich: Data Analysis (Pandas, Vizualizatsiya, SQL)", start: 31, end: 60 },
  { num: 3, name: "3-bosqich: Klassik Machine Learning (Scikit-learn, Boosting)", start: 61, end: 116 },
  { num: 4, name: "4-bosqich: Deep Learning (PyTorch, CV, NLP, Transformers)", start: 117, end: 172 },
  { num: 5, name: "5-bosqich: Kasbiy Ixtisoslashuv (DS / MLOps / GenAI)", start: 173, end: 228 },
];

const MAIN_KEYBOARD = {
  keyboard: [
    [{ text: "▶️ Darsni boshlash" }, { text: "🧠 Kunlik Test" }],
    [{ text: "📍 Holatim (Bosqich)" }, { text: "⏱ Fokus (50 daq)" }],
    [{ text: "📚 Bugungi dars" }, { text: "💼 LinkedIn Post" }],
    [{ text: "❄️ Muzlatish" }, { text: "✅ Topshirish" }],
  ],
  resize_keyboard: true,
  is_persistent: true,
};

function nowUzDate(): Date {
  // UTC + 5 hours (Asia/Tashkent)
  return new Date(Date.now() + 5 * 3600 * 1000);
}

function todayUzStr(): string {
  return nowUzDate().toISOString().slice(0, 10);
}

function formatUzTime(tsMs: number): string {
  const d = new Date(tsMs + 5 * 3600 * 1000);
  return d.toISOString().slice(11, 16);
}

function escapeHtml(input: string): string {
  return input
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function getStageForDay(day: number) {
  for (const st of STAGES_META) {
    if (day >= st.start && day <= st.end) return st;
  }
  return STAGES_META[STAGES_META.length - 1];
}

function getLessonForDay(day: number, track = "C"): LessonItem {
  const total = ROADMAP.total_days || 228;
  const clamped = Math.max(1, Math.min(day, total));
  for (const item of ROADMAP.lessons) {
    if (clamped >= item.start_day && clamped <= item.end_day) {
      if (!item.track || item.track === track) return item;
    }
  }
  return ROADMAP.lessons[ROADMAP.lessons.length - 1];
}

function makeAsciiBar(pct: number, width = 10): string {
  const filled = Math.round((Math.max(0, Math.min(100, pct)) / 100) * width);
  return "█".repeat(filled) + "░".repeat(Math.max(0, width - filled));
}

function buildProgressBar(done: number, total: number, width = 15): string {
  const ratio = Math.min(1, Math.max(0, done / Math.max(1, total)));
  const filled = Math.round(ratio * width);
  const bar = "█".repeat(filled) + "░".repeat(width - filled);
  return `[${bar}] ${(ratio * 100).toFixed(1)}% (${done}/${total} kun)`;
}

async function verifySecretConstantTime(provided: string, expected: string): Promise<boolean> {
  const encoder = new TextEncoder();
  const [pHash, eHash] = await Promise.all([
    crypto.subtle.digest("SHA-256", encoder.encode(provided)),
    crypto.subtle.digest("SHA-256", encoder.encode(expected)),
  ]);
  return crypto.subtle.timingSafeEqual(pHash, eHash);
}

async function sendTelegram(token: string, chatId: string, text: string, withKeyboard = true): Promise<void> {
  const payload: Record<string, unknown> = {
    chat_id: chatId,
    text,
    parse_mode: "HTML",
    disable_web_page_preview: true,
  };
  if (withKeyboard) {
    payload.reply_markup = MAIN_KEYBOARD;
  }
  const resp = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!resp.ok) {
    const errBody = await resp.text();
    console.error(JSON.stringify({ message: "telegram sendMessage failed", status: resp.status, error: errBody }));
  }
}

function getActiveStudyDayForToday(progress: ProgressData, today: string): { day: number; completedToday: boolean } {
  if (progress.last_completed_date === today) {
    const lastEntry = (progress.completed_days || [])[progress.completed_days.length - 1];
    const doneDay = lastEntry ? lastEntry.day : Math.max(1, (progress.current_day || 2) - 1);
    return { day: doneDay, completedToday: true };
  }
  return { day: progress.current_day || 1, completedToday: false };
}

interface QuizQuestion {
  question: string;
  options: string[];
  correct_index: number;
  explanation: string;
}

async function generateCloudQuiz(apiKey: string, day: number, lesson: LessonItem): Promise<QuizQuestion[]> {
  const prompt =
    `Siz AI/ML ustozi sifatida ${day}-kun mavzusi bo'yicha O'ZBEK TILIDA aynan 5 ta test savoli tuzing.\n` +
    `1-qism: ${lesson.theory}\n2-qism: ${lesson.practice}\n` +
    `Talablar: 3 ta savol 1-qism (kod natijasi va qoidalar), 2 ta savol 2-qism (matematik/amaliy mantiq) bo'yicha bo'lsin. ` +
    `Savol matni 240 belgidan, variantlar 90 belgidan, izoh ("explanation") 180 belgidan oshmasin.\n` +
    `Faqat JSON qaytaring: {"quiz":[{"question":"...","options":["A","B","C","D"],"correct_index":0,"explanation":"..."}]}`;

  const models = ["gemini-3.5-flash-lite", "gemini-3.5-flash"];
  let lastErr = "";
  for (const model of models) {
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${apiKey.trim()}`;
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contents: [{ role: "user", parts: [{ text: prompt }] }],
        generationConfig: { temperature: 0.55, responseMimeType: "application/json" },
      }),
    });
    if (!resp.ok) {
      lastErr = `${model} HTTP ${resp.status}`;
      continue;
    }
    try {
      const body = (await resp.json()) as {
        candidates?: Array<{ content?: { parts?: Array<{ text?: string }> } }>;
      };
      const raw = (body.candidates?.[0]?.content?.parts?.[0]?.text || "{}")
        .replace(/^```json\s*/i, "")
        .replace(/^```\s*/i, "")
        .replace(/```$/i, "")
        .trim();
      const parsed = JSON.parse(raw) as { quiz?: QuizQuestion[] };
      if (parsed.quiz && parsed.quiz.length > 0) return parsed.quiz;
    } catch (e) {
      lastErr = String(e);
    }
  }
  throw new Error(`Gemini API failed: ${lastErr}`);
}

async function generateCloudMiniLesson(apiKey: string, day: number, lesson: LessonItem): Promise<string> {
  const prompt =
    `O'ZBEK TILIDA ${day}-kun mavzusi bo'yicha telefonda o'qishga qulay, sodda lekin chuqur qisqa konspekt yozing (2500 belgidan oshmasin, faqat oddiy matn, HTML teglar ishlatmang):\n` +
    `1-qism: ${lesson.theory}\n2-qism: ${lesson.practice}\n` +
    `Tuzilishi:\n1) AI/ML da nimaga kerak?\n2) 1-qism qisqa tushuntirish va kichik kod namunasi\n3) 2-qism matematik/amaliy mohiyati va kodda yozilishi.`;

  const models = ["gemini-3.5-flash-lite", "gemini-3.5-flash"];
  let lastErr = "";
  for (const model of models) {
    const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${apiKey.trim()}`;
    const resp = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        contents: [{ role: "user", parts: [{ text: prompt }] }],
        generationConfig: { temperature: 0.35 },
      }),
    });
    if (!resp.ok) {
      lastErr = `${model} HTTP ${resp.status}`;
      continue;
    }
    const body = (await resp.json()) as {
      candidates?: Array<{ content?: { parts?: Array<{ text?: string }> } }>;
    };
    const txt = (body.candidates?.[0]?.content?.parts?.[0]?.text || "").trim();
    if (txt) return txt;
  }
  throw new Error(`Gemini API failed: ${lastErr}`);
}

async function sendTelegramQuizPolls(token: string, chatId: string, day: number, quiz: QuizQuestion[]): Promise<void> {
  for (let i = 0; i < Math.min(5, quiz.length); i++) {
    const q = quiz[i];
    const opts = (q.options || []).slice(0, 4).map((o) => ({ text: String(o).slice(0, 98) }));
    if (opts.length < 2) continue;
    const correctId = Math.max(0, Math.min(opts.length - 1, Number(q.correct_index) || 0));
    await fetch(`https://api.telegram.org/bot${token}/sendPoll`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        chat_id: chatId,
        question: `[${i + 1}/${Math.min(5, quiz.length)}] ${q.question}`.slice(0, 295),
        options: opts,
        is_anonymous: false,
        type: "quiz",
        correct_option_id: correctId,
        explanation: String(q.explanation || "").slice(0, 195),
      }),
    });
  }
}

function hasValidGithubToken(token: string | undefined): boolean {
  if (!token) return false;
  const t = token.trim();
  return t.length > 15 && t !== "none";
}

async function fetchProgressFromGithub(owner: string, repo: string, ghToken?: string): Promise<{ data: ProgressData; sha?: string }> {
  const headers: Record<string, string> = {
    Accept: "application/vnd.github+json",
    "User-Agent": "StudyDiscipline-Cloudflare-Worker",
  };
  if (hasValidGithubToken(ghToken)) {
    headers.Authorization = `Bearer ${ghToken!.trim()}`;
  }

  const apiUrl = `https://api.github.com/repos/${owner}/${repo}/contents/tracker/progress.json`;
  const resp = await fetch(apiUrl, { headers });
  if (resp.ok) {
    const body = (await resp.json()) as { content: string; sha: string };
    const decoded = Buffer.from(body.content.replace(/\n/g, ""), "base64").toString("utf-8");
    return { data: JSON.parse(decoded) as ProgressData, sha: body.sha };
  }

  // Fallback to raw URL
  const rawUrl = `https://raw.githubusercontent.com/${owner}/${repo}/main/tracker/progress.json?t=${Date.now()}`;
  const rawResp = await fetch(rawUrl, { headers: { "User-Agent": "StudyDiscipline-Cloudflare-Worker" } });
  if (!rawResp.ok) {
    throw new Error(`Failed to load progress.json from GitHub (${rawResp.status})`);
  }
  return { data: (await rawResp.json()) as ProgressData };
}

async function saveProgressToGithub(
  owner: string,
  repo: string,
  ghToken: string,
  progress: ProgressData,
  sha: string,
  commitMessage: string,
): Promise<boolean> {
  const apiUrl = `https://api.github.com/repos/${owner}/${repo}/contents/tracker/progress.json`;
  const encoded = Buffer.from(JSON.stringify(progress, null, 2) + "\n", "utf-8").toString("base64");
  const resp = await fetch(apiUrl, {
    method: "PUT",
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${ghToken.trim()}`,
      "Content-Type": "application/json",
      "User-Agent": "StudyDiscipline-Cloudflare-Worker",
    },
    body: JSON.stringify({
      message: `${commitMessage} [skip ci]`,
      content: encoded,
      sha,
      committer: {
        name: "github-actions[bot]",
        email: "41898282+github-actions[bot]@users.noreply.github.com",
      },
    }),
  });
  return resp.ok;
}

async function triggerGithubLinkedinWorkflow(owner: string, repo: string, ghToken: string): Promise<boolean> {
  const url = `https://api.github.com/repos/${owner}/${repo}/actions/workflows/discipline.yml/dispatches`;
  const resp = await fetch(url, {
    method: "POST",
    headers: {
      Accept: "application/vnd.github+json",
      Authorization: `Bearer ${ghToken.trim()}`,
      "Content-Type": "application/json",
      "User-Agent": "StudyDiscipline-Cloudflare-Worker",
    },
    body: JSON.stringify({
      ref: "main",
      inputs: { mode: "linkedin" },
    }),
  });
  return resp.status === 204 || resp.ok;
}

async function checkTodayGithubStudyCommits(owner: string, repo: string, today: string, ghToken?: string): Promise<string[]> {
  const headers: Record<string, string> = {
    Accept: "application/vnd.github+json",
    "User-Agent": "StudyDiscipline-Cloudflare-Worker",
  };
  if (hasValidGithubToken(ghToken)) {
    headers.Authorization = `Bearer ${ghToken!.trim()}`;
  }

  const sinceIso = `${today}T00:00:00+05:00`;
  const listUrl = `https://api.github.com/repos/${owner}/${repo}/commits?since=${encodeURIComponent(sinceIso)}&per_page=10`;
  const resp = await fetch(listUrl, { headers });
  if (!resp.ok) return [];

  const commits = (await resp.json()) as Array<{ sha: string }>;
  const studyExts = [".py", ".ipynb", ".sql", ".r", ".jl"];
  const found = new Set<string>();

  for (const c of commits.slice(0, 5)) {
    const detailResp = await fetch(`https://api.github.com/repos/${owner}/${repo}/commits/${c.sha}`, { headers });
    if (!detailResp.ok) continue;
    const detail = (await detailResp.json()) as { files?: Array<{ filename: string }> };
    for (const f of detail.files || []) {
      const name = f.filename;
      if (name.startsWith("tracker/") || name.startsWith(".github/") || name.startsWith("cloud-worker/")) continue;
      if (studyExts.some((ext) => name.toLowerCase().endsWith(ext))) {
        found.add(name);
      }
    }
  }
  return Array.from(found);
}

/**
 * Per-user SQLite Durable Object for 24/7 Pomodoro Focus Alarms & Cloud State Overlay.
 */
export class PomodoroTimer extends DurableObject<Env> {
  constructor(ctx: DurableObjectState, env: Env) {
    super(ctx, env);
    ctx.blockConcurrencyWhile(async () => {
      this.ctx.storage.sql.exec(`
        CREATE TABLE IF NOT EXISTS timer_state (
          id INTEGER PRIMARY KEY CHECK (id = 1),
          mode TEXT,
          end_ts INTEGER NOT NULL DEFAULT 0,
          minutes INTEGER NOT NULL DEFAULT 50
        );
        INSERT OR IGNORE INTO timer_state (id, mode, end_ts, minutes) VALUES (1, NULL, 0, 50);

        CREATE TABLE IF NOT EXISTS focus_stats (
          id INTEGER PRIMARY KEY CHECK (id = 1),
          extra_minutes INTEGER NOT NULL DEFAULT 0,
          extra_sessions INTEGER NOT NULL DEFAULT 0
        );
        INSERT OR IGNORE INTO focus_stats (id, extra_minutes, extra_sessions) VALUES (1, 0, 0);

        CREATE TABLE IF NOT EXISTS frozen_days (
          day_date TEXT PRIMARY KEY
        );
      `);
    });
  }

  async getCloudOverlay(): Promise<CloudOverlay> {
    const stats = this.ctx.storage.sql
      .exec<{ extra_minutes: number; extra_sessions: number }>("SELECT extra_minutes, extra_sessions FROM focus_stats WHERE id = 1")
      .one();
    const frozenRows = this.ctx.storage.sql.exec<{ day_date: string }>("SELECT day_date FROM frozen_days").toArray();
    return {
      extraFocusMinutes: stats.extra_minutes,
      extraFocusSessions: stats.extra_sessions,
      frozenDates: frozenRows.map((r) => r.day_date),
    };
  }

  async startFocus(durationMinutes: number): Promise<string> {
    const row = this.ctx.storage.sql
      .exec<{ mode: string | null; end_ts: number }>("SELECT mode, end_ts FROM timer_state WHERE id = 1")
      .one();

    const now = Date.now();
    if (row.mode === "work" && row.end_ts > now) {
      const remSec = Math.max(0, Math.floor((row.end_ts - now) / 1000));
      return (
        `⏳ <b>Fokus sessiyasi davom etmoqda!</b>\n` +
        `Yana <b>${Math.floor(remSec / 60)} daqiqa ${remSec % 60} soniya</b> qoldi.\n\n` +
        `<i>To'xtatish uchun: /stop_fokus</i>`
      );
    }

    const dur = Math.max(1, Math.min(180, durationMinutes));
    const endTs = now + dur * 60_000;
    this.ctx.storage.sql.exec("UPDATE timer_state SET mode = 'work', end_ts = ?, minutes = ? WHERE id = 1", endTs, dur);
    await this.ctx.storage.setAlarm(endTs);

    return (
      `⏱ <b>${dur} DAQIQALIK FOKUS BOSHLANDI! (24/7 Bulutli Taymer)</b>\n\n` +
      `🔕 Telefonni ovozsiz qilib chetga qo'ying va faqat dars ustida ishlang.\n` +
      `🏁 Tugash vaqti: <b>${formatUzTime(endTs)}</b>\n\n` +
      `<i>To'xtatish kerak bo'lsa: /stop_fokus</i>`
    );
  }

  async stopFocus(): Promise<string> {
    const row = this.ctx.storage.sql
      .exec<{ mode: string | null; end_ts: number }>("SELECT mode, end_ts FROM timer_state WHERE id = 1")
      .one();
    if (!row.mode || row.end_ts <= Date.now()) {
      this.ctx.storage.sql.exec("UPDATE timer_state SET mode = NULL, end_ts = 0 WHERE id = 1");
      await this.ctx.storage.deleteAlarm();
      return "ℹ️ Hozir aktiv fokus taymer yo'q.";
    }
    this.ctx.storage.sql.exec("UPDATE timer_state SET mode = NULL, end_ts = 0 WHERE id = 1");
    await this.ctx.storage.deleteAlarm();
    return "🛑 <b>Fokus taymer to'xtatildi.</b>";
  }

  async addFrozenDate(dayDate: string): Promise<void> {
    this.ctx.storage.sql.exec("INSERT OR IGNORE INTO frozen_days (day_date) VALUES (?)", dayDate);
  }

  override async alarm(): Promise<void> {
    const row = this.ctx.storage.sql
      .exec<{ mode: string | null; minutes: number }>("SELECT mode, minutes FROM timer_state WHERE id = 1")
      .one();

    if (row.mode === "work") {
      const mins = row.minutes || 50;
      this.ctx.storage.sql.exec(
        "UPDATE focus_stats SET extra_minutes = extra_minutes + ?, extra_sessions = extra_sessions + 1 WHERE id = 1",
        mins,
      );
      const stats = this.ctx.storage.sql
        .exec<{ extra_minutes: number; extra_sessions: number }>("SELECT extra_minutes, extra_sessions FROM focus_stats WHERE id = 1")
        .one();

      const breakEnd = Date.now() + 10 * 60_000;
      this.ctx.storage.sql.exec("UPDATE timer_state SET mode = 'break', end_ts = ?, minutes = 10 WHERE id = 1", breakEnd);
      await this.ctx.storage.setAlarm(breakEnd);

      let baseMinutes = 0;
      let baseSessions = 0;
      try {
        const { data, sha } = await fetchProgressFromGithub(
          this.env.GITHUB_OWNER,
          this.env.GITHUB_REPO,
          this.env.GITHUB_TOKEN,
        );
        baseMinutes = data.total_focus_minutes || 0;
        baseSessions = data.focus_sessions_completed || 0;
        if (sha && hasValidGithubToken(this.env.GITHUB_TOKEN)) {
          data.total_focus_minutes = baseMinutes + mins;
          data.focus_sessions_completed = baseSessions + 1;
          const synced = await saveProgressToGithub(
            this.env.GITHUB_OWNER,
            this.env.GITHUB_REPO,
            this.env.GITHUB_TOKEN,
            data,
            sha,
            `chore(focus): +${mins}m Pomodoro session`,
          );
          if (synced) {
            this.ctx.storage.sql.exec("UPDATE focus_stats SET extra_minutes = 0, extra_sessions = 0 WHERE id = 1");
            baseMinutes = data.total_focus_minutes;
            baseSessions = data.focus_sessions_completed;
          }
        }
      } catch (err) {
        console.error(JSON.stringify({ message: "focus github sync skipped", error: String(err) }));
      }

      const currentOverlay = this.ctx.storage.sql
        .exec<{ extra_minutes: number; extra_sessions: number }>("SELECT extra_minutes, extra_sessions FROM focus_stats WHERE id = 1")
        .one();
      const totalMins = baseMinutes + currentOverlay.extra_minutes;
      const totalSess = baseSessions + currentOverlay.extra_sessions || stats.extra_sessions;

      await sendTelegram(
        this.env.TELEGRAM_BOT_TOKEN,
        this.env.TELEGRAM_CHAT_ID,
        `🔔 <b>${mins} DAQIQALIK FOKUS YAKUNLANDI! Barakalla!</b> 🎉\n\n` +
          `🧠 Jami fokus: <b>${(totalMins / 60).toFixed(1)} soat</b> (${totalSess}-sessiya)\n` +
          `☕ Endi <b>10 daqiqa tanaffus</b> boshlandi — ekrandan uzoqlashing, suv iching!\n` +
          `<i>(10 daqiqadan so'ng sizni yana chaqiraman)</i>`,
      );
    } else if (row.mode === "break") {
      this.ctx.storage.sql.exec("UPDATE timer_state SET mode = NULL, end_ts = 0, minutes = 50 WHERE id = 1");
      await sendTelegram(
        this.env.TELEGRAM_BOT_TOKEN,
        this.env.TELEGRAM_CHAT_ID,
        "🚀 <b>10 daqiqalik tanaffus tugadi!</b>\n\n" +
          "Keyingi raundni boshlaymizmi? Pastdagi <b><code>⏱ Fokus (50 daq)</code></b> tugmasini bosing!",
      );
    }
  }
}

function mergeProgressWithOverlay(progress: ProgressData, overlay: CloudOverlay): ProgressData {
  const mergedFrozen = Array.from(new Set([...(progress.frozen_dates || []), ...overlay.frozenDates]));
  const extraFrozenUsed = mergedFrozen.length - (progress.frozen_dates || []).length;
  return {
    ...progress,
    frozen_dates: mergedFrozen,
    streak_freezes: Math.max(0, (progress.streak_freezes ?? 1) - extraFrozenUsed),
    total_focus_minutes: (progress.total_focus_minutes || 0) + overlay.extraFocusMinutes,
    focus_sessions_completed: (progress.focus_sessions_completed || 0) + overlay.extraFocusSessions,
  };
}

function buildHolatMessage(progress: ProgressData, todayCommits: string[]): string {
  const today = todayUzStr();
  const currentDay = progress.current_day || 1;
  const track = progress.specialization_track || "C";
  const lesson = getLessonForDay(currentDay, track);
  const curStage = getStageForDay(currentDay);
  const completedSet = new Set((progress.completed_days || []).map((c) => c.day));
  const totalDays = ROADMAP.total_days || 228;
  const overallBar = buildProgressBar(completedSet.size, totalDays);

  const dayInStage = currentDay - curStage.start + 1;
  const stageLen = curStage.end - curStage.start + 1;

  let todayBadge = "⏳ Bugun hali GitHub'ga kod yuklanmadi";
  if (progress.last_completed_date === today) {
    todayBadge = "✅ Bugungi reja BAJARILGAN";
  } else if ((progress.frozen_dates || []).includes(today)) {
    todayBadge = "❄️ Bugun Muzlatish (Freeze) yoqilgan";
  } else if (todayCommits.length > 0) {
    todayBadge = `📝 GitHub'da kod topildi (<code>${escapeHtml(todayCommits.join(", "))}</code>) — tasdiqlash uchun <code>✅ Topshirish</code> bosing`;
  }

  const stageLines: string[] = [];
  for (const st of STAGES_META) {
    const stTotal = st.end - st.start + 1;
    let stDone = 0;
    for (let d = st.start; d <= st.end; d++) {
      if (completedSet.has(d)) stDone++;
    }
    const pct = (stDone / stTotal) * 100;
    const miniBar = makeAsciiBar(pct, 8);
    if (currentDay >= st.start && currentDay <= st.end) {
      stageLines.push(`🟢 <b>${st.num}-bosqich:</b> <code>${miniBar}</code> <b>${stDone}/${stTotal}</b> 👈 <i>(Hozir shu yerdasiz)</i>`);
    } else if (currentDay > st.end && stDone === stTotal) {
      stageLines.push(`✅ <b>${st.num}-bosqich:</b> <code>${miniBar}</code> ${stDone}/${stTotal}`);
    } else {
      stageLines.push(`⚪ ${st.num}-bosqich: <code>${miniBar}</code> ${stDone}/${stTotal}`);
    }
  }

  const focusMins = progress.total_focus_minutes || 0;
  const focusSess = progress.focus_sessions_completed || 0;

  return (
    `📍 <b>HOZIRGI MANZILINGIZ VA HOLATINGIZ (24/7 Cloud)</b>\n\n` +
    `🏛 <b>Bosqich:</b> ${escapeHtml(curStage.name)}\n` +
    `   └ <i>Bosqichning <b>${dayInStage}/${stageLen}</b>-kuni (qoldi: ${stageLen - dayInStage + 1} kun)</i>\n` +
    `📅 <b>Hafta:</b> ${escapeHtml(lesson.week)}\n` +
    `🎯 <b>Umumiy kun:</b> <b>${currentDay}-kun</b> / ${totalDays}\n` +
    `🔥 <b>Streak:</b> ${progress.streak || 0} kun (Rekord: ${progress.longest_streak || 0} kun) | ❄️ <b>Himoya:</b> ${progress.streak_freezes ?? 1} ta\n` +
    `⏱ <b>Fokus vaqti:</b> ${(focusMins / 60).toFixed(1)} soat (${focusSess} ta Pomodoro)\n` +
    `📌 <b>Bugungi holat:</b> ${todayBadge}\n\n` +
    `📊 <b>Bosqichlar bo'yicha xarita:</b>\n` +
    `${stageLines.join("\n")}\n\n` +
    `📈 <b>Umumiy:</b> <code>${overallBar}</code>`
  );
}

function buildBugunMessage(progress: ProgressData): string {
  const day = progress.current_day || 1;
  const track = progress.specialization_track || "C";
  const lesson = getLessonForDay(day, track);
  const curStage = getStageForDay(day);
  return (
    `📚 <b>NAVBATDAGI DARS: ${day}-KUN / 228</b>\n\n` +
    `🏛 <b>${escapeHtml(curStage.name)}</b>\n` +
    `📅 <i>${escapeHtml(lesson.week)}</i>\n\n` +
    `💻 <b>1-qism:</b>\n${escapeHtml(lesson.theory)}\n\n` +
    `📐 <b>2-qism:</b>\n${escapeHtml(lesson.practice)}`
  );
}

function buildRejaMessage(progress: ProgressData): string {
  const currentDay = progress.current_day || 1;
  const completedSet = new Set((progress.completed_days || []).map((c) => c.day));
  const track = progress.specialization_track || "C";
  const trackNames: Record<string, string> = {
    A: "A — Data Scientist (Biznes Tahlil va Statistika)",
    B: "B — ML Engineer / MLOps",
    C: "C — AI Programmer / GenAI & LLM",
  };

  const lines = ["🗺 <b>TO'LIQ 6 BOSQICHLI YO'L XARITASI</b>\n"];
  for (const st of STAGES_META) {
    const stTotal = st.end - st.start + 1;
    let stDone = 0;
    for (let d = st.start; d <= st.end; d++) {
      if (completedSet.has(d)) stDone++;
    }
    const isCurrent = currentDay >= st.start && currentDay <= st.end;
    const isDone = currentDay > st.end && stDone === stTotal;
    const icon = isCurrent ? "🟢" : isDone ? "✅" : "⚪";
    const pointer = isCurrent ? " 👈 <b>HOZIR SHU YERDASIZ</b>" : "";
    lines.push(
      `${icon} <b>${escapeHtml(st.name)}</b>\n` +
        `   Kunlar: <code>${st.start}–${st.end}</code> | Bajarildi: <b>${stDone}/${stTotal}</b>${pointer}\n`,
    );
  }
  lines.push(
    `♾ <b>6-bosqich: Portfolio, Kaggle va Ishga tayyorgarlik</b> (Doimiy)\n\n` +
      `🎯 <i>5-bosqich uchun tanlangan yo'nalish: ${escapeHtml(trackNames[track] || track)}</i>`,
  );
  return lines.join("\n");
}

function buildLinkedinPostText(progress: ProgressData, owner: string, repo: string): string {
  const completed = progress.completed_days || [];
  const doneCount = completed.length;
  const totalDays = ROADMAP.total_days || 228;
  const streak = progress.streak || 1;
  const focusMins = progress.total_focus_minutes || 0;
  const track = progress.specialization_track || "C";
  const lastDoneDay = completed.length > 0 ? completed[completed.length - 1].day : 1;
  const curStage = getStageForDay(lastDoneDay);
  const weekNum = Math.max(1, Math.floor((lastDoneDay - 1) / 7) + 1);
  const repoUrl = `https://github.com/${owner}/${repo}`;

  if (doneCount <= 2) {
    return (
      `🚀 228 kunlik Data Science, Machine Learning & AI Engineering marafonini boshladim!\n\n` +
      `Ko'pchilik katta o'quv dasturlarini ishtiyoq bilan boshlaydi, lekin 1–2 haftadan keyin intizom (discipline) tushib ketadi. ` +
      `Shu muammoni muhandislarcha hal qilish uchun o'zim uchun 24/7 bulutli nazoratchi tizim yozdim:\n\n` +
      `🤖 Python + Cloudflare Workers + GitHub Actions + Telegram Bot:\n` +
      `• Har kuni 6 bosqichli (228 kunlik) reja asosida aniq Python va Matematika topshiriqlarini yuboradi;\n` +
      `• 50/10 Pomodoro fokus taymeri va Duolingo uslubidagi Streak Freeze himoyasiga ega;\n` +
      `• Kechqurun soat 22:00 da GitHub va lokal papkamni tekshiradi — kod yozilmagan bo'lsa, qat'iy ogohlantiradi;\n` +
      `• Cloudflare Workers orqali 24/7 uxlamasdan ishlaydi va jonli HTML Dashboard yangilanib boradi.\n\n` +
      `🔗 Loyiha va kodlar (GitHub): ${repoUrl}\n\n` +
      `#MachineLearning #DataScience #ArtificialIntelligence #Python #CloudflareWorkers #BuildInPublic #TUIT`
    );
  }

  const recent = completed.slice(-7);
  const bullets: string[] = [];
  const seen = new Set<string>();
  for (const ent of recent) {
    const les = getLessonForDay(ent.day, track);
    const shortT = les.theory.split(":").slice(1).join(":").trim().replace(/\.$/, "") || les.theory;
    if (!seen.has(shortT)) {
      seen.add(shortT);
      bullets.push(`✅ ${ent.day}-kun: ${shortT}`);
    }
  }
  const focusLine = focusMins >= 30 ? `⏱ Fokus vaqti: ${(focusMins / 60).toFixed(1)} soat chuqur amaliyot\n` : "";

  return (
    `📊 ${weekNum}-hafta sarhisobi | 228 kunlik AI & ML Engineering (#BuildInPublic)\n\n` +
    `🏛 Joriy bosqich: ${curStage.name}\n` +
    `🔥 Uzluksiz Streak: ${streak} kun (${doneCount}/${totalDays} kun yakunlandi)\n` +
    `${focusLine}\n` +
    `Bu haftada o'zlashtirgan asosiy mavzularim va amaliyotlarim:\n` +
    `${bullets.slice(0, 5).join("\n")}\n\n` +
    `🔗 Barcha kodlar va kunlik progress (GitHub): ${repoUrl}\n\n` +
    `#MachineLearning #DataScience #AI #Python #DeepLearning #BuildInPublic #TUIT`
  );
}

async function handleTelegramUpdate(update: TelegramUpdate, env: Env, ctx: ExecutionContext): Promise<void> {
  const msg = update.message;
  if (!msg || !msg.chat) return;

  const chatId = String(msg.chat.id);
  if (chatId !== env.TELEGRAM_CHAT_ID.trim()) {
    console.log(JSON.stringify({ message: "ignored unauthorized chat", chatId }));
    return;
  }

  const text = (msg.text || "").trim();
  const low = text.toLowerCase();
  const pomoStub = ctx.exports.PomodoroTimer.getByName(chatId);

  // Fast Pomodoro commands don't even need to wait on GitHub if stopping/starting
  if (low.startsWith("/stop_fokus")) {
    const reply = await pomoStub.stopFocus();
    await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, reply);
    return;
  }

  if (low.startsWith("/fokus") || low.includes("fokus")) {
    const parts = low.split(/\s+/);
    let dur = 50;
    if (parts.length >= 2 && /^\d+$/.test(parts[1])) {
      dur = parseInt(parts[1], 10);
    }
    const reply = await pomoStub.startFocus(dur);
    await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, reply);
    return;
  }

  const [{ data: rawProgress, sha }, overlay] = await Promise.all([
    fetchProgressFromGithub(env.GITHUB_OWNER, env.GITHUB_REPO, env.GITHUB_TOKEN),
    pomoStub.getCloudOverlay(),
  ]);
  const progress = mergeProgressWithOverlay(rawProgress, overlay);
  const today = todayUzStr();

  if (low.startsWith("/start") || low.startsWith("/holat") || low.includes("holatim")) {
    const commits =
      progress.last_completed_date === today
        ? []
        : await checkTodayGithubStudyCommits(env.GITHUB_OWNER, env.GITHUB_REPO, today, env.GITHUB_TOKEN);
    await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, buildHolatMessage(progress, commits));
    return;
  }

  if (low.startsWith("/bugun") || low.includes("bugungi dars")) {
    await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, buildBugunMessage(progress));
    return;
  }

  if (low.startsWith("/reja") || low.includes("barcha bosqichlar")) {
    await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, buildRejaMessage(progress));
    return;
  }

  if (low.startsWith("/test") || low.includes("kunlik test")) {
    const active = getActiveStudyDayForToday(progress, today);
    let targetDay = active.day;
    const parts = low.split(/\s+/);
    if (low.startsWith("/test") && parts.length >= 2 && /^\d+$/.test(parts[1])) {
      const requested = parseInt(parts[1], 10);
      if (requested >= 1 && requested <= active.day) {
        targetDay = requested;
      }
    }
    const lesson = getLessonForDay(targetDay, progress.specialization_track || "C");
    const extraNote = active.completedToday
      ? `\n✅ <i>Bugungi ${active.day}-kun bajarilgan — shu mavzuni mustahkamlash uchun yangi savollar tuzilyapti (${progress.current_day}-kun ertaga ochiladi!).</i>`
      : `\n<i>(Javobni belgilab, izohini ko'rish uchun 💡 lampochkani bosing!)</i>`;

    await sendTelegram(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      `🧠 <b>${targetDay}-kun mavzusi bo'yicha 5 ta interaktiv Viktorina savoli tayyorlanmoqda...</b>${extraNote}`,
    );
    try {
      const quiz = await generateCloudQuiz(env.GEMINI_API_KEY, targetDay, lesson);
      if (quiz.length === 0) {
        await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, "⚠️ Test savollarini tuzishda vaqtinchalik xatolik yuz berdi.");
        return;
      }
      await sendTelegramQuizPolls(env.TELEGRAM_BOT_TOKEN, chatId, targetDay, quiz);
    } catch (err) {
      console.error(JSON.stringify({ message: "cloud quiz failed", error: String(err) }));
      await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, "⚠️ Gemini AI bilan bog'lanishda xatolik yuz berdi, birozdan keyin qayta urinib ko'ring.");
    }
    return;
  }

  if (low.startsWith("/darslik")) {
    const active = getActiveStudyDayForToday(progress, today);
    const lesson = getLessonForDay(active.day, progress.specialization_track || "C");
    await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, `📖 <b>${active.day}-kun mobil konspekti tayyorlanmoqda...</b>`);
    try {
      const summary = await generateCloudMiniLesson(env.GEMINI_API_KEY, active.day, lesson);
      await sendTelegram(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        `📖 <b>${active.day}-KUN QISQA KONSPEKTI</b>\n\n${escapeHtml(summary.slice(0, 3700))}\n\n💻 <i>To'liq kodlar, 5 ta masala va interaktiv sahifa uchun kompyuterda <code>boshlash.bat</code> ni oching!</i>`,
      );
    } catch (err) {
      console.error(JSON.stringify({ message: "cloud mini lesson failed", error: String(err) }));
      await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, "⚠️ Konspekt tayyorlashda xatolik yuz berdi.");
    }
    return;
  }

  if (low.startsWith("/boshlash") || low.includes("darsni boshlash")) {
    const day = progress.current_day || 1;
    if (progress.last_completed_date === today) {
      const lastEntry = progress.completed_days[progress.completed_days.length - 1];
      const doneDay = lastEntry ? lastEntry.day : Math.max(1, day - 1);
      await sendTelegram(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        `⛔ <b>BIR KUNDA FAQAT BITTA DARS BO'LADI!</b>\n\n` +
          `✅ Siz bugungi normani allaqachon bajargansiz (<b>${doneDay}-kun</b>).\n` +
          `🔥 Joriy Streak: <b>${progress.streak || 1} kun</b>\n\n` +
          `📅 Navbatdagi <b>${day}-kun</b> darsi ertaga ochiladi!`,
      );
      return;
    }

    const curStage = getStageForDay(day);
    const lesson = getLessonForDay(day, progress.specialization_track || "C");
    const relPath = `${curStage.num}-bosqich/${day}-dars.py`;
    await sendTelegram(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      `▶️ <b>${day}-KUN DARSI REJASI VA FAYLI</b>\n\n` +
        `📄 <b>Fayl nomi:</b> <code>${escapeHtml(relPath)}</code>\n` +
        `💻 <b>1-qism:</b> ${escapeHtml(lesson.theory)}\n` +
        `📐 <b>2-qism:</b> ${escapeHtml(lesson.practice)}\n\n` +
        `🖥 <i>Kompyuter yonida bo'lsangiz papkadagi <b><code>boshlash.bat</code></b> ustiga ikki marta bosing — to'liq o'zbekcha <b>Darslik + Test</b> brauzerda, <b>5 ta amaliy masala</b> esa VS Code'da avtomatik ochiladi!</i>\n` +
        `📱 <i>Telefondan qisqa konspekt o'qish uchun: /darslik | Bilimni sinash uchun: <code>🧠 Kunlik Test</code></i>`,
    );
    return;
  }

  if (low.startsWith("/freeze") || low.includes("muzlatish")) {
    if (progress.last_completed_date === today) {
      await sendTelegram(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        "✅ <b>Bugun dars allaqachon bajarilgan!</b> Muzlatish sarflashga hojat yo'q. 🔥",
      );
      return;
    }
    if ((progress.frozen_dates || []).includes(today)) {
      await sendTelegram(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        `❄️ <b>Bugun (${today}) uchun Muzlatish allaqachon yoqilgan!</b>\n` +
          `🔥 Streakingiz (${progress.streak || 0} kun) himoyalangan. Qolgan himoyalar: ${progress.streak_freezes ?? 0} ta.`,
      );
      return;
    }
    const freezes = progress.streak_freezes ?? 0;
    if (freezes <= 0) {
      await sendTelegram(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        "⚠️ <b>Sizda hozircha bo'sh ❄️ Muzlatish qolmagan!</b>\n\n" +
          "💡 Har <b>7 kun uzluksiz</b> dars topshirganingizda +1 ta ❄️ Muzlatish bonus beriladi.",
      );
      return;
    }

    await pomoStub.addFrozenDate(today);
    if (sha && hasValidGithubToken(env.GITHUB_TOKEN)) {
      rawProgress.streak_freezes = Math.max(0, (rawProgress.streak_freezes ?? 1) - 1);
      rawProgress.frozen_dates = Array.from(new Set([...(rawProgress.frozen_dates || []), today]));
      await saveProgressToGithub(
        env.GITHUB_OWNER,
        env.GITHUB_REPO,
        env.GITHUB_TOKEN,
        rawProgress,
        sha,
        `chore(freeze): activate streak freeze for ${today}`,
      );
    }

    await sendTelegram(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      `❄️ <b>STREAK FREEZE YOQILDI! (${today})</b>\n\n` +
        `🛡 <b>${progress.streak || 0} kunlik</b> streakingiz bugun kuyib ketmaydi.\n` +
        `❄️ Qolgan muzlatishlar: <b>${freezes - 1} ta</b>`,
    );
    return;
  }

  if (low.startsWith("/linkedin") || low.includes("linkedin")) {
    if (hasValidGithubToken(env.GITHUB_TOKEN)) {
      const triggered = await triggerGithubLinkedinWorkflow(env.GITHUB_OWNER, env.GITHUB_REPO, env.GITHUB_TOKEN);
      if (triggered) {
        await sendTelegram(
          env.TELEGRAM_BOT_TOKEN,
          chatId,
          "🎨 <b>Bulutli serverda HD rasm va LinkedIn post tayyorlanmoqda!</b>\n<i>(~20 soniya ichida 1200×675 rasm va matn shu yerga keladi)</i>",
        );
        return;
      }
    }
    const postText = buildLinkedinPostText(progress, env.GITHUB_OWNER, env.GITHUB_REPO);
    await sendTelegram(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      "💼 <b>LinkedIn 'Build in Public' uchun tayyor post matni:</b>\n<i>(HD rasm bilan birga olish uchun kompyuterda <code>python tracker/discipline_bot.py --linkedin</code> yoki GitHub Actions ishlating)</i>",
    );
    await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, escapeHtml(postText));
    return;
  }

  if (low.startsWith("/bajarildi") || low.includes("topshirish")) {
    if (progress.last_completed_date === today) {
      await sendTelegram(env.TELEGRAM_BOT_TOKEN, chatId, "✅ Bugungi dars allaqachon bajarilgan va hisobga olingan! 🔥");
      return;
    }

    const pushedFiles = await checkTodayGithubStudyCommits(env.GITHUB_OWNER, env.GITHUB_REPO, today, env.GITHUB_TOKEN);
    if (pushedFiles.length === 0) {
      await sendTelegram(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        "⚠️ <b>GitHub'da bugun yuklangan yangi dars kodi topilmadi!</b>\n\n" +
          "💻 Kompyuterda kodni yozib bo'lgach, papkadagi <b><code>topshirish.bat</code></b> faylini ikki marta bosing — u kodingizni avtomatik GitHub'ga yuklaydi va streakni yangilaydi!",
      );
      return;
    }

    if (sha && hasValidGithubToken(env.GITHUB_TOKEN)) {
      const doneDay = rawProgress.current_day || 1;
      rawProgress.streak = (rawProgress.streak || 0) + 1;
      rawProgress.longest_streak = Math.max(rawProgress.longest_streak || 1, rawProgress.streak);
      rawProgress.last_completed_date = today;
      rawProgress.completed_days.push({ day: doneDay, date: today, files: pushedFiles });
      rawProgress.current_day = Math.min(ROADMAP.total_days || 228, doneDay + 1);
      await saveProgressToGithub(
        env.GITHUB_OWNER,
        env.GITHUB_REPO,
        env.GITHUB_TOKEN,
        rawProgress,
        sha,
        `chore(tracker): confirm Day ${doneDay} via Telegram Cloud`,
      );
      const bar = buildProgressBar(rawProgress.completed_days.length, ROADMAP.total_days || 228);
      await sendTelegram(
        env.TELEGRAM_BOT_TOKEN,
        chatId,
        `✅ <b>BARAKALLA! ${doneDay}-kun vazifasi bulutda tasdiqlandi!</b>\n\n` +
          `📂 <b>GitHub kod:</b> <code>${escapeHtml(pushedFiles.join(", "))}</code>\n` +
          `🔥 <b>Streak:</b> ${rawProgress.streak} kun\n` +
          `📊 <code>${bar}</code>`,
      );
      return;
    }

    await sendTelegram(
      env.TELEGRAM_BOT_TOKEN,
      chatId,
      `📝 GitHub'da bugungi kodingiz topildi (<code>${escapeHtml(pushedFiles.join(", "))}</code>)!\n` +
        `Yakuniy tasdiqlash uchun kompyuterda <code>topshirish.bat</code> ni bosing (yoki kechki 22:00 da GitHub Actions avtomatik tasdiqlaydi).`,
    );
    return;
  }

  await sendTelegram(
    env.TELEGRAM_BOT_TOKEN,
    chatId,
    "👇 Pastdagi menyu tugmalaridan birini tanlang (/holat, /bugun, /reja, /fokus, /linkedin, /freeze):",
  );
}

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);

    if (request.method === "GET" && url.pathname === "/health") {
      return Response.json({ ok: true, service: "study-discipline-bot", mode: "24/7-cloudflare-worker" });
    }

    if (request.method === "POST" && url.pathname === "/webhook") {
      try {
        const providedSecret = request.headers.get("X-Telegram-Bot-Api-Secret-Token") || "";
        const isValid = await verifySecretConstantTime(providedSecret, env.WEBHOOK_SECRET);
        if (!isValid) {
          console.error(JSON.stringify({ message: "invalid webhook secret", path: url.pathname }));
          return Response.json({ error: "Unauthorized" }, { status: 401 });
        }

        const update = (await request.json()) as TelegramUpdate;
        console.log(JSON.stringify({ message: "telegram webhook update", updateId: update.update_id }));
        ctx.waitUntil(
          handleTelegramUpdate(update, env, ctx).catch((err) => {
            console.error(
              JSON.stringify({
                message: "failed processing telegram update",
                error: err instanceof Error ? err.message : String(err),
              }),
            );
          }),
        );
        return Response.json({ ok: true });
      } catch (error) {
        const message = error instanceof Error ? error.message : "Unknown error";
        console.error(JSON.stringify({ message: "webhook handler error", error: message }));
        return Response.json({ error: "Internal server error" }, { status: 500 });
      }
    }

    return Response.json({ status: "StudyDiscipline 24/7 Telegram Webhook Active" });
  },
} satisfies ExportedHandler<Env>;
