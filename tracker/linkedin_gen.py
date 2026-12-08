#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LinkedIn 'Build in Public' post matni va 1200x675 HD PNG kartochka generatori.
"""

import html
import json
import os
import shutil
import subprocess
from pathlib import Path

from dashboard_gen import STAGES_META, compute_stage_stats, get_lesson_for_day, get_stage_for_day

TRACKER_DIR = Path(__file__).resolve().parent
ROOT_DIR = TRACKER_DIR.parent
ROADMAP_PATH = TRACKER_DIR / "roadmap.json"
PROGRESS_PATH = TRACKER_DIR / "progress.json"
CARD_HTML_PATH = TRACKER_DIR / "_linkedin_card_temp.html"
CARD_PNG_PATH = TRACKER_DIR / "linkedin_card.png"


def detect_repo_display_url() -> str:
    if (ROOT_DIR / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "remote", "get-url", "origin"],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
                check=False,
            )
            url = proc.stdout.strip()
            if url:
                url = url.removesuffix(".git")
                url = url.replace("https://", "").replace("http://", "")
                return url
        except OSError:
            pass
    return "github.com/shahzodbekavazxonov/StudyDiscipline"


def find_headless_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    for cmd in ("google-chrome", "chromium", "msedge"):
        found = shutil.which(cmd)
        if found:
            return found
    return None


def build_card_html(roadmap: dict, progress: dict) -> str:
    completed = progress.get("completed_days", [])
    done_count = len(completed)
    total_days = roadmap.get("total_days", 228)
    current_day = progress.get("current_day", 1)
    last_done_day = completed[-1]["day"] if completed else 1
    streak = progress.get("streak", 1)
    focus_mins = progress.get("total_focus_minutes", 0)
    track = progress.get("specialization_track", "C")
    cur_stage = get_stage_for_day(last_done_day)
    pct = (done_count / max(1, total_days)) * 100
    week_num = max(1, (last_done_day - 1) // 7 + 1)
    repo_url = detect_repo_display_url()

    # Oxirgi o'rganilgan 3 ta kun mavzulari
    recent_entries = completed[-3:] if completed else [{"day": 1}]
    topic_chips = []
    for ent in recent_entries:
        d = ent["day"]
        les = get_lesson_for_day(roadmap, d, track)
        short_th = les["theory"].split(":", 1)[-1].strip()
        if len(short_th) > 105:
            short_th = short_th[:102] + "..."
        topic_chips.append(f'<div class="topic-item"><span class="day-tag">Day {d}</span> {html.escape(short_th)}</div>')

    # Bosqichlar zanjiri
    stage_pills = []
    short_names = ["1. Python & Math", "2. Data Analysis", "3. Classic ML", "4. Deep Learning", "5. GenAI & MLOps"]
    for idx, st in enumerate(compute_stage_stats(progress)):
        cls = "st-pill active" if st["num"] == cur_stage["num"] else ("st-pill done" if st["state"] == "done" else "st-pill")
        stage_pills.append(f'<div class="{cls}">{html.escape(short_names[idx])}</div>')

    headline = (
        "228-Day AI &amp; ML Engineering Journey"
        if done_count <= 2
        else f"Week {week_num} Summary • AI &amp; ML Engineering"
    )
    focus_val = f"{focus_mins / 60:.1f} hrs" if focus_mins >= 30 else "2.5–3h / day"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1200px;
    height: 675px;
    overflow: hidden;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: #070d19;
    color: #f8fafc;
  }}
  .canvas {{
    width: 1200px;
    height: 675px;
    padding: 44px 52px;
    background:
      radial-gradient(circle at 88% 15%, rgba(56, 189, 248, 0.20), transparent 42%),
      radial-gradient(circle at 12% 88%, rgba(34, 197, 94, 0.16), transparent 40%),
      linear-gradient(135deg, #0b1325 0%, #0f172a 55%, #09101f 100%);
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border: 2px solid rgba(56, 189, 248, 0.28);
  }}
  .top-row {{
    display: flex;
    justify-content: space-between;
    align-items: center;
  }}
  .pill {{
    background: rgba(56, 189, 248, 0.14);
    border: 1px solid rgba(56, 189, 248, 0.45);
    color: #38bdf8;
    padding: 7px 18px;
    border-radius: 999px;
    font-weight: 700;
    font-size: 15px;
    letter-spacing: 0.8px;
  }}
  .repo {{
    color: #94a3b8;
    font-size: 16px;
    font-weight: 600;
    background: rgba(15, 23, 42, 0.8);
    border: 1px solid #334155;
    padding: 7px 16px;
    border-radius: 10px;
  }}
  .title-block h1 {{
    font-size: 44px;
    font-weight: 800;
    letter-spacing: -0.5px;
    margin-top: 8px;
    background: linear-gradient(90deg, #ffffff 0%, #bae6fd 65%, #38bdf8 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}
  .subtitle {{
    color: #94a3b8;
    font-size: 19px;
    margin-top: 6px;
  }}
  .metrics {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 18px;
    margin-top: 10px;
  }}
  .m-card {{
    background: rgba(30, 41, 59, 0.72);
    border: 1px solid rgba(148, 163, 184, 0.22);
    border-radius: 16px;
    padding: 18px 20px;
  }}
  .m-label {{
    color: #94a3b8;
    font-size: 13px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.8px;
  }}
  .m-val {{
    font-size: 30px;
    font-weight: 800;
    margin-top: 6px;
  }}
  .stages-bar {{
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 10px;
  }}
  .st-pill {{
    text-align: center;
    padding: 10px 8px;
    border-radius: 10px;
    background: rgba(15, 23, 42, 0.75);
    border: 1px solid #334155;
    color: #64748b;
    font-size: 14px;
    font-weight: 700;
  }}
  .st-pill.active {{
    background: rgba(56, 189, 248, 0.2);
    border: 2px solid #38bdf8;
    color: #f8fafc;
    box-shadow: 0 0 18px rgba(56, 189, 248, 0.25);
  }}
  .st-pill.done {{
    background: rgba(34, 197, 94, 0.18);
    border: 1px solid #22c55e;
    color: #86efac;
  }}
  .topics-box {{
    background: rgba(15, 23, 42, 0.68);
    border: 1px solid #334155;
    border-radius: 14px;
    padding: 14px 20px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .topics-title {{
    font-size: 13px;
    font-weight: 700;
    color: #38bdf8;
    text-transform: uppercase;
    letter-spacing: 0.8px;
  }}
  .topic-item {{
    font-size: 16px;
    color: #e2e8f0;
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .day-tag {{
    background: rgba(34, 197, 94, 0.2);
    color: #4ade80;
    border: 1px solid rgba(34, 197, 94, 0.4);
    font-size: 12px;
    font-weight: 700;
    padding: 2px 9px;
    border-radius: 6px;
    min-width: 58px;
    text-align: center;
  }}
  .footer {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 24px;
  }}
  .author {{
    font-size: 17px;
    font-weight: 700;
    color: #e2e8f0;
  }}
  .author span {{
    color: #94a3b8;
    font-weight: 500;
  }}
  .bar-wrap {{
    flex: 1;
    max-width: 440px;
    height: 12px;
    background: #0f172a;
    border: 1px solid #334155;
    border-radius: 999px;
    overflow: hidden;
  }}
  .bar-fill {{
    height: 100%;
    width: {max(pct, 2.5):.1f}%;
    background: linear-gradient(90deg, #22c55e, #38bdf8);
    border-radius: 999px;
  }}
</style>
</head>
<body>
  <div class="canvas">
    <div class="top-row">
      <div class="pill">🚀 BUILD IN PUBLIC • AI &amp; ML ROADMAP</div>
      <div class="repo">{html.escape(repo_url)}</div>
    </div>

    <div class="title-block">
      <h1>{headline}</h1>
      <div class="subtitle">Automated accountability with Python, GitHub Actions &amp; Telegram Bot</div>
    </div>

    <div class="metrics">
      <div class="m-card">
        <div class="m-label">🔥 Active Streak</div>
        <div class="m-val" style="color: #fbbf24;">{streak} {'Day' if streak == 1 else 'Days'}</div>
      </div>
      <div class="m-card">
        <div class="m-label">📊 Completed</div>
        <div class="m-val" style="color: #4ade80;">{done_count} / {total_days}</div>
      </div>
      <div class="m-card">
        <div class="m-label">🏛 Current Stage</div>
        <div class="m-val" style="color: #38bdf8;">Stage {cur_stage['num']} / 5</div>
      </div>
      <div class="m-card">
        <div class="m-label">⏱ Study Rhythm</div>
        <div class="m-val" style="color: #c084fc;">{html.escape(focus_val)}</div>
      </div>
    </div>

    <div class="stages-bar">
      {''.join(stage_pills)}
    </div>

    <div class="topics-box">
      <div class="topics-title">✅ Latest Completed Milestones</div>
      {''.join(topic_chips)}
    </div>

    <div class="footer">
      <div class="author">Shahzod Avazxonov <span>• AI &amp; Computer Engineering @ TUIT</span></div>
      <div class="bar-wrap"><div class="bar-fill"></div></div>
    </div>
  </div>
</body>
</html>
"""


def render_card_png_pillow_fallback(roadmap: dict, progress: dict, out_path: Path) -> bool:
    try:
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGB", (1200, 675), color=(11, 19, 37))
        draw = ImageDraw.Draw(img)
        draw.rounded_rectangle([24, 24, 1176, 651], radius=20, outline=(56, 189, 248), width=3)
        font_lg = ImageFont.load_default()
        done_count = len(progress.get("completed_days", []))
        total_days = roadmap.get("total_days", 228)
        streak = progress.get("streak", 1)
        draw.text((60, 70), "BUILD IN PUBLIC - 228-DAY AI & ML ROADMAP", fill=(56, 189, 248), font=font_lg)
        draw.text((60, 140), f"Completed: {done_count}/{total_days} days | Streak: {streak} days", fill=(248, 250, 252), font=font_lg)
        draw.text((60, 200), f"Repo: https://{detect_repo_display_url()}", fill=(148, 163, 184), font=font_lg)
        img.save(out_path, "PNG")
        return out_path.exists()
    except Exception:
        return False


def generate_linkedin_card_png() -> Path | None:
    roadmap = json.loads(ROADMAP_PATH.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    html_str = build_card_html(roadmap, progress)
    CARD_HTML_PATH.write_text(html_str, encoding="utf-8")

    browser = find_headless_browser()
    if browser:
        if CARD_PNG_PATH.exists():
            try:
                CARD_PNG_PATH.unlink()
            except OSError:
                pass
        file_uri = CARD_HTML_PATH.resolve().as_uri()
        cmd = [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--window-size=1200,675",
            f"--screenshot={CARD_PNG_PATH.resolve()}",
            file_uri,
        ]
        try:
            subprocess.run(cmd, capture_output=True, timeout=20, check=False)
        except (OSError, subprocess.TimeoutExpired):
            pass

    try:
        if CARD_HTML_PATH.exists():
            CARD_HTML_PATH.unlink()
    except OSError:
        pass

    if CARD_PNG_PATH.exists() and CARD_PNG_PATH.stat().st_size > 1000:
        return CARD_PNG_PATH

    if render_card_png_pillow_fallback(roadmap, progress, CARD_PNG_PATH):
        return CARD_PNG_PATH
    return None


def generate_linkedin_post_text() -> str:
    roadmap = json.loads(ROADMAP_PATH.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    completed = progress.get("completed_days", [])
    done_count = len(completed)
    total_days = roadmap.get("total_days", 228)
    streak = progress.get("streak", 1)
    focus_mins = progress.get("total_focus_minutes", 0)
    track = progress.get("specialization_track", "C")
    last_done_day = completed[-1]["day"] if completed else 1
    cur_stage = get_stage_for_day(last_done_day)
    week_num = max(1, (last_done_day - 1) // 7 + 1)
    repo_url = f"https://{detect_repo_display_url()}"

    if done_count <= 2:
        return (
            "🚀 228 kunlik Data Science, Machine Learning & AI Engineering marafonini boshladim!\n\n"
            "Ko'pchilik katta o'quv dasturlarini ishtiyoq bilan boshlaydi, lekin 1–2 haftadan keyin intizom (discipline) tushib ketadi. "
            "Shu muammoni muhandislarcha hal qilish uchun darslarni boshlashdan oldin o'zim uchun maxsus nazoratchi tizim yozdim:\n\n"
            "🤖 Python + Telegram Discipline Bot:\n"
            "• Har kuni 6 bosqichli (228 kunlik) reja asosida aniq Python va Matematika topshiriqlarini yuboradi;\n"
            "• Bir tugmada dars shablonini VS Code'da ochadi va 50/10 Pomodoro fokus vaqtini hisoblaydi;\n"
            "• Kechqurun soat 22:00 da GitHub va lokal papkamni tekshiradi — kod yozilmagan bo'lsa, qat'iy ogohlantiradi;\n"
            "• GitHub Actions orqali 24/7 bulutda ishlaydi va jonli HTML Dashboard yangilanib boradi.\n\n"
            "📚 Yo'l xaritasi: Python & Chiziqli Algebra -> Pandas & SQL -> Scikit-learn & Boosting -> PyTorch, CV & NLP -> GenAI & LLM Agents.\n\n"
            "Har hafta o'rganganlarim va yozgan kodlarimni #BuildInPublic formatida ulashib boraman!\n\n"
            f"🔗 Loyiha va kodlar (GitHub): {repo_url}\n\n"
            "#MachineLearning #DataScience #ArtificialIntelligence #Python #BuildInPublic #TUIT #SoftwareEngineering"
        )

    recent = completed[-7:]
    bullets = []
    seen_theories = set()
    for ent in recent:
        les = get_lesson_for_day(roadmap, ent["day"], track)
        short_t = les["theory"].split(":", 1)[-1].strip().rstrip(".")
        if short_t not in seen_theories:
            seen_theories.add(short_t)
            bullets.append(f"✅ { ent['day'] }-kun: {short_t}")
    bullets_str = "\n".join(bullets[:5])
    focus_line = f"⏱ Fokus vaqti: {focus_mins / 60:.1f} soat chuqur amaliyot\n" if focus_mins >= 30 else ""

    return (
        f"📊 {week_num}-hafta sarhisobi | 228 kunlik AI & ML Engineering (#BuildInPublic)\n\n"
        f"🏛 Joriy bosqich: {cur_stage['name']}\n"
        f"🔥 Uzluksiz Streak: {streak} kun ({done_count}/{total_days} kun yakunlandi)\n"
        f"{focus_line}\n"
        f"Bu haftada o'zlashtirgan asosiy mavzularim va amaliyotlarim:\n"
        f"{bullets_str}\n\n"
        f"💡 Asosiy qoida: hech bir formulani shunchaki yodlamasdan, avval Python'da noldan kodga aylantirib tekshiryapman.\n\n"
        f"🔗 Barcha kodlar va kunlik progress (GitHub): {repo_url}\n\n"
        f"#MachineLearning #DataScience #AI #Python #DeepLearning #BuildInPublic #TUIT"
    )


if __name__ == "__main__":
    p = generate_linkedin_card_png()
    print(f"PNG: {p}")
    print("-" * 50)
    print(generate_linkedin_post_text())
