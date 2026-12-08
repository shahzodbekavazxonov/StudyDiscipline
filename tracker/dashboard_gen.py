#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dashboard.html va README.md ichidagi jonli 'Hozir qaysi bosqichdaman?' blokini yangilovchi modul.
"""

import datetime
import html
import json
from pathlib import Path

TRACKER_DIR = Path(__file__).resolve().parent
ROOT_DIR = TRACKER_DIR.parent
ROADMAP_PATH = TRACKER_DIR / "roadmap.json"
PROGRESS_PATH = TRACKER_DIR / "progress.json"
README_PATH = ROOT_DIR / "README.md"
DASHBOARD_PATH = ROOT_DIR / "dashboard.html"

STAGES_META = [
    {"num": 1, "name": "1-bosqich: Python va Matematik Poydevor", "start": 1, "end": 30},
    {"num": 2, "name": "2-bosqich: Data Analysis (Pandas, Vizualizatsiya, SQL)", "start": 31, "end": 60},
    {"num": 3, "name": "3-bosqich: Klassik Machine Learning (Scikit-learn, Boosting)", "start": 61, "end": 116},
    {"num": 4, "name": "4-bosqich: Deep Learning (PyTorch, CV, NLP, Transformers)", "start": 117, "end": 172},
    {"num": 5, "name": "5-bosqich: Kasbiy Ixtisoslashuv (DS / MLOps / GenAI)", "start": 173, "end": 228},
]


def get_stage_for_day(day: int) -> dict:
    for st in STAGES_META:
        if st["start"] <= day <= st["end"]:
            return st
    return STAGES_META[-1]


def get_lesson_for_day(roadmap: dict, day: int, track: str = "C") -> dict:
    total = roadmap.get("total_days", 228)
    clamped = max(1, min(day, total))
    for item in roadmap.get("lessons", []):
        if item["start_day"] <= clamped <= item["end_day"]:
            t = item.get("track")
            if t is None or t == track:
                return item
    return roadmap["lessons"][-1]


def compute_stage_stats(progress: dict) -> list[dict]:
    completed_set = {entry["day"] for entry in progress.get("completed_days", [])}
    current_day = progress.get("current_day", 1)
    stats = []
    for st in STAGES_META:
        total_in_stage = st["end"] - st["start"] + 1
        done_in_stage = sum(1 for d in range(st["start"], st["end"] + 1) if d in completed_set)
        pct = (done_in_stage / total_in_stage) * 100
        if st["start"] <= current_day <= st["end"]:
            state = "current"
        elif current_day > st["end"] and done_in_stage == total_in_stage:
            state = "done"
        elif done_in_stage > 0:
            state = "partial"
        else:
            state = "upcoming"
        stats.append(
            {
                **st,
                "total": total_in_stage,
                "done": done_in_stage,
                "pct": pct,
                "state": state,
            }
        )
    return stats


def make_ascii_bar(pct: float, width: int = 12) -> str:
    filled = round((pct / 100.0) * width)
    return "█" * filled + "░" * (width - filled)


def update_readme(roadmap: dict, progress: dict) -> None:
    current_day = progress.get("current_day", 1)
    track = progress.get("specialization_track", "C")
    lesson = get_lesson_for_day(roadmap, current_day, track)
    cur_stage = get_stage_for_day(current_day)
    completed_days = progress.get("completed_days", [])
    total_days = roadmap.get("total_days", 228)
    overall_pct = (len(completed_days) / max(1, total_days)) * 100
    overall_bar = make_ascii_bar(overall_pct, 18)
    stage_stats = compute_stage_stats(progress)

    day_in_stage = current_day - cur_stage["start"] + 1
    stage_len = cur_stage["end"] - cur_stage["start"] + 1
    freezes = progress.get("streak_freezes", 1)
    focus_mins = progress.get("total_focus_minutes", 0)
    focus_sess = progress.get("focus_sessions_completed", 0)
    focus_hrs_str = f"{focus_mins / 60:.1f} soat ({focus_sess} sessiya)"

    rows = []
    for st in stage_stats:
        bar = make_ascii_bar(st["pct"], 10)
        if st["state"] == "current":
            icon = "🟢 **JORIY**"
            name_fmt = f"**{st['name']}**"
        elif st["state"] == "done":
            icon = "✅ Tugallangan"
            name_fmt = st["name"]
        else:
            icon = "⚪ Navbatda"
            name_fmt = st["name"]
        rows.append(
            f"| {icon} | {name_fmt} | `{st['start']}–{st['end']}` | `{bar}` **{st['done']}/{st['total']}** ({st['pct']:.0f}%) |"
        )

    stages_table = "\n".join(rows)

    block = f"""<!-- PROGRESS_START -->
## 📍 Hozirgi Holatim (Jonli Kuzatuv)

- **🏛 Joriy Bosqich:** **{cur_stage['name']}** *(bosqichning {day_in_stage}/{stage_len}-kuni)*
- **📅 Joriy Hafta:** {lesson['week']}
- **🎯 Navbatdagi Dars:** **{current_day}-kun / {total_days}**
  - 💻 *{lesson['theory']}*
  - 📐 *{lesson['practice']}*
- **🔥 Uzluksiz Streak:** **{progress.get('streak', 0)} kun** *(Rekord: {progress.get('longest_streak', 0)} kun)* | **❄️ Muzlatish (Freeze):** **{freezes} ta**
- **⏱ Fokus Vaqti (Pomodoro):** **{focus_hrs_str}**
- **📊 Umumiy Progress:** `{overall_bar}` **{len(completed_days)}/{total_days} kun ({overall_pct:.1f}%)**

| Holat | Bosqich | Kunlar | Bajarilishi |
| :--- | :--- | :---: | :--- |
{stages_table}
<!-- PROGRESS_END -->"""

    if README_PATH.exists():
        content = README_PATH.read_text(encoding="utf-8")
        if "<!-- PROGRESS_START -->" in content and "<!-- PROGRESS_END -->" in content:
            before = content.split("<!-- PROGRESS_START -->")[0]
            after = content.split("<!-- PROGRESS_END -->")[1]
            new_content = before + block + after
        else:
            parts = content.split("\n---\n", 1)
            if len(parts) == 2:
                new_content = parts[0] + "\n\n---\n\n" + block + "\n\n---\n" + parts[1]
            else:
                new_content = block + "\n\n" + content
        README_PATH.write_text(new_content, encoding="utf-8")


def generate_html_dashboard(roadmap: dict, progress: dict) -> None:
    current_day = progress.get("current_day", 1)
    track = progress.get("specialization_track", "C")
    lesson = get_lesson_for_day(roadmap, current_day, track)
    cur_stage = get_stage_for_day(current_day)
    completed_map = {entry["day"]: entry for entry in progress.get("completed_days", [])}
    total_days = roadmap.get("total_days", 228)
    done_count = len(completed_map)
    overall_pct = (done_count / max(1, total_days)) * 100
    stage_stats = compute_stage_stats(progress)
    day_in_stage = current_day - cur_stage["start"] + 1
    stage_len = cur_stage["end"] - cur_stage["start"] + 1
    freezes = progress.get("streak_freezes", 1)
    focus_mins = progress.get("total_focus_minutes", 0)
    focus_sess = progress.get("focus_sessions_completed", 0)
    focus_hrs_str = f"{focus_mins / 60:.1f} soat ({focus_sess} sessiya)"

    stage_cards_html = []
    for st in stage_stats:
        is_cur = st["state"] == "current"
        badge = (
            '<span class="badge badge-current">📍 HOZIR SHU BOSQICHDASIZ</span>'
            if is_cur
            else ('<span class="badge badge-done">✅ TUGALLANGAN</span>' if st["state"] == "done" else '<span class="badge badge-upcoming">⏳ NAVBATDA</span>')
        )
        card_cls = "stage-card active-stage" if is_cur else "stage-card"

        # Kun katakchalari
        cells = []
        for d in range(st["start"], st["end"] + 1):
            l_item = get_lesson_for_day(roadmap, d, track)
            tip = html.escape(f"{d}-kun | {l_item['week']}\n• {l_item['theory']}\n• {l_item['practice']}")
            if d in completed_map:
                info = completed_map[d]
                files_tip = ", ".join(info.get("files", []))
                extra = html.escape(f"\n✅ Bajarilgan: {info.get('date', '')} ({files_tip})")
                cells.append(f'<div class="day-cell done" title="{tip}{extra}">{d}</div>')
            elif d == current_day:
                cells.append(f'<div class="day-cell current" title="🎯 NAVBATDAGI DARS:\n{tip}">{d}</div>')
            else:
                cells.append(f'<div class="day-cell" title="{tip}">{d}</div>')

        cells_html = "".join(cells)
        stage_cards_html.append(
            f"""
            <div class="{card_cls}">
              <div class="stage-header">
                <div>
                  <h3>{html.escape(st['name'])}</h3>
                  <span class="stage-range">{st['start']}–{st['end']}-kunlar ({st['done']}/{st['total']} kun bajarildi)</span>
                </div>
                {badge}
              </div>
              <div class="progress-track">
                <div class="progress-fill" style="width: {st['pct']:.1f}%"></div>
              </div>
              <div class="days-grid">{cells_html}</div>
            </div>
            """
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI/ML 228 Kunlik O'quv Xaritasi — {html.escape(progress.get('student_name', 'Shahzod'))}</title>
  <style>
    :root {{
      --bg: #0f172a;
      --card: #1e293b;
      --card-active: #1e3a5f;
      --border: #334155;
      --accent: #38bdf8;
      --green: #22c55e;
      --amber: #f59e0b;
      --text: #f8fafc;
      --muted: #94a3b8;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      padding: 28px 18px 60px;
    }}
    .container {{ max-width: 1050px; margin: 0 auto; }}
    .hero {{
      background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
      border: 1px solid var(--accent);
      border-radius: 16px;
      padding: 26px;
      margin-bottom: 24px;
      box-shadow: 0 10px 30px rgba(56, 189, 248, 0.12);
    }}
    .hero-top {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 14px;
      margin-bottom: 18px;
    }}
    .where-pill {{
      display: inline-block;
      background: rgba(56, 189, 248, 0.16);
      color: var(--accent);
      border: 1px solid rgba(56, 189, 248, 0.4);
      padding: 5px 14px;
      border-radius: 999px;
      font-weight: 600;
      font-size: 0.9rem;
      margin-bottom: 8px;
    }}
    h1 {{ font-size: 1.6rem; font-weight: 700; }}
    .stats-row {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px;
      margin: 18px 0;
    }}
    .stat-box {{
      background: rgba(15, 23, 42, 0.65);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 14px 16px;
    }}
    .stat-label {{ font-size: 0.82rem; color: var(--muted); }}
    .stat-value {{ font-size: 1.35rem; font-weight: 700; margin-top: 4px; }}
    .today-card {{
      background: rgba(56, 189, 248, 0.08);
      border-left: 4px solid var(--accent);
      border-radius: 10px;
      padding: 16px 18px;
      margin-top: 14px;
    }}
    .today-card h2 {{ font-size: 1.1rem; color: var(--accent); margin-bottom: 8px; }}
    .today-card p {{ margin: 6px 0; font-size: 0.95rem; }}
    .progress-track {{
      width: 100%;
      height: 10px;
      background: #0f172a;
      border-radius: 999px;
      overflow: hidden;
      margin: 12px 0;
      border: 1px solid var(--border);
    }}
    .progress-fill {{
      height: 100%;
      background: linear-gradient(90deg, #22c55e, #38bdf8);
      border-radius: 999px;
      transition: width 0.4s ease;
    }}
    .stage-card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px;
      margin-bottom: 16px;
    }}
    .stage-card.active-stage {{
      border: 2px solid var(--accent);
      background: linear-gradient(180deg, rgba(30, 58, 95, 0.55), var(--card));
    }}
    .stage-header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
    }}
    .stage-range {{ font-size: 0.85rem; color: var(--muted); }}
    .badge {{
      padding: 4px 12px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 700;
    }}
    .badge-current {{ background: rgba(56, 189, 248, 0.2); color: var(--accent); border: 1px solid var(--accent); }}
    .badge-done {{ background: rgba(34, 197, 94, 0.2); color: var(--green); border: 1px solid var(--green); }}
    .badge-upcoming {{ background: rgba(148, 163, 184, 0.15); color: var(--muted); }}
    .days-grid {{
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 12px;
    }}
    .day-cell {{
      width: 34px;
      height: 34px;
      border-radius: 8px;
      background: #0f172a;
      border: 1px solid var(--border);
      color: var(--muted);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 0.78rem;
      font-weight: 600;
      cursor: pointer;
    }}
    .day-cell.done {{
      background: rgba(34, 197, 94, 0.22);
      border-color: var(--green);
      color: #86efac;
    }}
    .day-cell.current {{
      background: var(--accent);
      border-color: #fff;
      color: #0f172a;
      font-weight: 800;
      box-shadow: 0 0 12px rgba(56, 189, 248, 0.8);
      transform: scale(1.08);
    }}
    .legend {{
      display: flex;
      gap: 18px;
      font-size: 0.85rem;
      color: var(--muted);
      margin: 18px 0 12px;
    }}
    .dot {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-right: 6px; vertical-align: middle; }}
  </style>
</head>
<body>
  <div class="container">
    <div class="hero">
      <div class="hero-top">
        <div>
          <span class="where-pill">📍 Hozirgi manzilingiz: {html.escape(cur_stage['name'])}</span>
          <h1>🚀 Data Science, ML & AI — Shaxsiy O'quv Paneli</h1>
        </div>
      </div>

      <div class="stats-row">
        <div class="stat-box">
          <div class="stat-label">Joriy Bosqich Ichida</div>
          <div class="stat-value">{cur_stage['num']}-bosqich ({day_in_stage}/{stage_len}-kun)</div>
        </div>
        <div class="stat-box">
          <div class="stat-label">Umumiy Kun</div>
          <div class="stat-value">{current_day}-kun / {total_days}</div>
        </div>
        <div class="stat-box">
          <div class="stat-label">🔥 Streak &amp; ❄️ Himoya</div>
          <div class="stat-value" style="color: var(--amber);">{progress.get('streak', 0)} kun <span style="font-size:0.9rem;color:#38bdf8;">({progress.get('streak_freezes', 1)} ❄️)</span></div>
        </div>
        <div class="stat-box">
          <div class="stat-label">⏱ Fokus (Pomodoro)</div>
          <div class="stat-value" style="color: #a78bfa;">{progress.get('total_focus_minutes', 0) / 60:.1f} s <span style="font-size:0.85rem;color:var(--muted);">({progress.get('focus_sessions_completed', 0)} ta)</span></div>
        </div>
        <div class="stat-box">
          <div class="stat-label">📊 Umumiy Bajarildi</div>
          <div class="stat-value" style="color: var(--green);">{done_count} kun ({overall_pct:.1f}%)</div>
        </div>
      </div>

      <div class="progress-track" style="height: 14px;">
        <div class="progress-fill" style="width: {max(overall_pct, 1.0):.1f}%"></div>
      </div>

      <div class="today-card">
        <h2>🎯 Navbatdagi vazifa: {current_day}-kun — {html.escape(lesson['week'])}</h2>
        <p>💻 <strong>1-qism:</strong> {html.escape(lesson['theory'])}</p>
        <p>📐 <strong>2-qism:</strong> {html.escape(lesson['practice'])}</p>
      </div>
    </div>

    <div class="legend">
      <span><span class="dot" style="background: rgba(34,197,94,0.5); border:1px solid #22c55e;"></span>Bajarilgan kunlar (sichqonchani olib borsangiz mavzu chiqadi)</span>
      <span><span class="dot" style="background: #38bdf8;"></span>Hozirgi navbatdagi kun ({current_day}-kun)</span>
      <span><span class="dot" style="background: #0f172a; border:1px solid #334155;"></span>Kelgusi kunlar</span>
    </div>

    {''.join(stage_cards_html)}
  </div>
</body>
</html>
"""
    DASHBOARD_PATH.write_text(html_doc, encoding="utf-8")


def refresh_all_views() -> None:
    roadmap = json.loads(ROADMAP_PATH.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    update_readme(roadmap, progress)
    generate_html_dashboard(roadmap, progress)


if __name__ == "__main__":
    refresh_all_views()
    print("✅ dashboard.html va README.md muvaffaqiyatli yangilandi!")
