#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gemini AI yordamida har kunlik:
  1) Sodda va chuqur O'zbekcha interaktiv HTML Darslik (<kun>-darslik.html)
  2) VS Code uchun 5 ta aniq amaliy masala (<kun>-dars.py)
  3) Telegram lampochkali Quiz Poll savollari (5 ta)
yaratuvchi modul.
"""

import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from dashboard_gen import get_lesson_for_day, get_stage_for_day

TRACKER_DIR = Path(__file__).resolve().parent
ROOT_DIR = TRACKER_DIR.parent
ROADMAP_PATH = TRACKER_DIR / "roadmap.json"
PROGRESS_PATH = TRACKER_DIR / "progress.json"
ENV_PATH = ROOT_DIR / ".env"

GEMINI_MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite"]


def load_env() -> None:
    if not ENV_PATH.exists():
        return
    for raw in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        if k.strip() and k.strip() not in os.environ:
            os.environ[k.strip()] = v.strip().strip('"').strip("'")


def get_curated_resources(day: int) -> list[dict[str, str]]:
    """Har bir bosqich va mavzuga mos eng top, tekshirilgan bepul o'quv manbalari."""
    if 1 <= day <= 7:
        return [
            {"title": "3Blue1Brown — Essence of Linear Algebra (Vizual Vektor va Matritsalar)", "url": "https://www.youtube.com/playlist?list=PLZHQObOWTQDPD3MizzM2xVFitgF8hE_ab"},
            {"title": "Kaggle Learn — Python (Qisqa interaktiv kurs)", "url": "https://www.kaggle.com/learn/python"},
            {"title": "W3Schools Python Tutorial (Tezkor sintaksis ma'lumotnomasi)", "url": "https://www.w3schools.com/python/"},
        ]
    if 8 <= day <= 14:
        return [
            {"title": "3Blue1Brown — Essence of Calculus (Hosila va Gradient mantiqi)", "url": "https://www.youtube.com/playlist?list=PLZHQObOWTQDMsr9K-rj53DwvrMYO3t5Yr"},
            {"title": "Git & GitHub Official Cheat Sheet", "url": "https://education.github.com/git-cheat-sheet-education.pdf"},
            {"title": "Real Python — Object-Oriented Programming (OOP)", "url": "https://realpython.com/python3-object-oriented-programming/"},
        ]
    if 15 <= day <= 21:
        return [
            {"title": "StatQuest with Josh Starmer — Statistics Fundamentals", "url": "https://www.youtube.com/playlist?list=PLblh5JKOoLUK0FLuzwntyYI10UQFUhsY9"},
            {"title": "Seeing Theory — Vizual Ehtimollar Nazariyasi va Statistika", "url": "https://seeing-theory.brown.edu/"},
        ]
    if 22 <= day <= 30:
        return [
            {"title": "NumPy Official — Absolute Beginners Guide", "url": "https://numpy.org/doc/stable/user/absolute_beginners.html"},
            {"title": "StatQuest — Linear Regression & Gradient Descent, Clearly Explained", "url": "https://www.youtube.com/watch?v=sDv4f4s2SB8"},
        ]
    if 31 <= day <= 60:
        return [
            {"title": "Kaggle Learn — Pandas & Data Cleaning", "url": "https://www.kaggle.com/learn/pandas"},
            {"title": "Kaggle Learn — Data Visualization (Seaborn)", "url": "https://www.kaggle.com/learn/data-visualization"},
            {"title": "SQLBolt — Interactive SQL Lessons", "url": "https://sqlbolt.com/"},
        ]
    if 61 <= day <= 116:
        return [
            {"title": "StatQuest — Machine Learning Playlist", "url": "https://www.youtube.com/playlist?list=PLblh5JKOoLUICTaGLRoHQDuF_7q2GfuJF"},
            {"title": "Scikit-learn Official User Guide", "url": "https://scikit-learn.org/stable/user_guide.html"},
            {"title": "Kaggle Learn — Intro & Intermediate Machine Learning", "url": "https://www.kaggle.com/learn/intro-to-machine-learning"},
        ]
    if 117 <= day <= 172:
        return [
            {"title": "Andrej Karpathy — Neural Networks: Zero to Hero", "url": "https://www.youtube.com/playlist?list=PLAqhIrjkxbuWI23v9cThsA9GvCAUhRvKZ"},
            {"title": "PyTorch Official — Learn the Basics", "url": "https://pytorch.org/tutorials/beginner/basics/intro.html"},
            {"title": "Hugging Face — NLP & LLM Course", "url": "https://huggingface.co/learn/nlp-course"},
        ]
    return [
        {"title": "FastAPI Official Tutorial", "url": "https://fastapi.tiangolo.com/tutorial/"},
        {"title": "LangChain & LangGraph Academy", "url": "https://academy.langchain.com/"},
        {"title": "Kaggle Competitions (Amaliyot)", "url": "https://www.kaggle.com/competitions"},
    ]


def call_gemini_json(prompt: str, timeout: int = 75) -> dict:
    load_env()
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY topilmadi (.env faylni tekshiring).")

    payload = json.dumps(
        {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.35,
                "responseMimeType": "application/json",
            },
        }
    ).encode("utf-8")

    last_err: Exception | None = None
    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                raw_text = body["candidates"][0]["content"]["parts"][0]["text"].strip()
                return json.loads(raw_text)
        except Exception as exc:
            last_err = exc
            continue
    raise RuntimeError(f"Gemini API xatosi: {last_err}")


def generate_daily_lesson_bundle(day: int, lesson: dict) -> dict:
    prompt = f"""Siz kuchli Senior AI/ML Muhandis va mahoratli O'zbek ustozi sifatida talabaga {day}-kun darsligini tayyorlab berasiz.

DARS MA'LUMOTLARI:
- Kun: {day}-kun (228 kunlik Data Science, ML & AI dasturi)
- Bosqich: {lesson['stage']}
- Hafta: {lesson['week']}
- 1-qism: {lesson['theory']}
- 2-qism: {lesson['practice']}

QAT'IY TALABLAR:
1. Barcha tushuntirishlar O'ZBEK TILIDA juda ravon, sodda (yangi o'rganuvchiga tushunarli hayotiy misollar bilan), LEKIN texnik va matematik jihatdan CHUQUR bo'lsin.
2. "ai_connection" qismida bu bugungi ikkala mavzu haqiqiy Sun'iy Intellekt / Neyron tarmoq / Data Science'da AYNAN qayerda va qanday ishlashini aniq tushuntiring.
3. Har bir bo'limda 2 tadan to'liq, ishlaydigan va har qatori o'zbekcha izohlangan Python kod misollari bo'lsin.
4. "exercises" ro'yxatida AYNAN 5 TA amaliy masala bo'lsin (1-3-masalalar 1-qism bo'yicha osondan o'rtaga; 4-5-masalalar 2-qism matematikani/amaliyotni Python'da noldan kodlash bo'yicha). TAYYOR YECHIM KODINI YOZMANG — faqat aniq masala sharti, kirish/chiqish namunasi va qisqa yo'nalish (hint) yozing!
5. "quiz" ro'yxatida AYNAN 5 TA test savol bo'lsin (3 ta nazariy/kod natijasini topish + 2 ta matematik/amaliy mantiq). Har bir savolda 4 ta variant ("options"), to'g'ri javob indeksi ("correct_index": 0..3) va qisqa aniq izoh ("explanation" — 180 belgidan oshmasin, chunki Telegram Quiz Poll ham ishlatadi) bo'lsin. Savol matni ("question") 250 belgidan, variantlar ("options") 95 belgidan oshmasin!

Faqat quyidagi JSON strukturasini qaytaring:
{{
  "title": "Dars sarlavhasi",
  "ai_connection": "Bu mavzular AI va ML modellarida qayerda ishlatiladi? (3-5 jumla)",
  "part1": {{
    "heading": "1-qism sarlavhasi",
    "explanation_paragraphs": ["1-paragraf (sodda kirish va analogiya)", "2-paragraf (chuqur texnik qoidalar va muhim detallar)", "3-paragraf (ko'p uchraydigan xatolar va best practices)"],
    "code_examples": [
      {{"title": "1-misol nomi", "code": "# Python kodi...", "explanation": "Kod qanday ishlashi izohi"}},
      {{"title": "2-misol nomi", "code": "# Python kodi...", "explanation": "Kod qanday ishlashi izohi"}}
    ]
  }},
  "part2": {{
    "heading": "2-qism sarlavhasi",
    "explanation_paragraphs": ["1-paragraf (intuitiv va geometrik/amaliy ma'nosi)", "2-paragraf (matematik formula va hisoblash qoidasi — oddiy matn/belgilar bilan tushunarli yozing)", "3-paragraf (Python'da buni noldan qanday ifodalaymiz?)"],
    "code_examples": [
      {{"title": "1-matematik/amaliy kod misoli", "code": "# Python kodi...", "explanation": "Izoh"}},
      {{"title": "2-matematik/amaliy kod misoli", "code": "# Python kodi...", "explanation": "Izoh"}}
    ]
  }},
  "exercises": [
    {{"num": 1, "level": "Oson", "title": "Masala nomi", "task": "Aniq sharti", "example_io": "Kirish: ... -> Chiqish: ...", "hint": "Kichik yo'nalish"}},
    {{"num": 2, "level": "O'rta", "title": "Masala nomi", "task": "Aniq sharti", "example_io": "Kirish: ... -> Chiqish: ...", "hint": "Kichik yo'nalish"}},
    {{"num": 3, "level": "O'rta", "title": "Masala nomi", "task": "Aniq sharti", "example_io": "Kirish: ... -> Chiqish: ...", "hint": "Kichik yo'nalish"}},
    {{"num": 4, "level": "Matematika -> Kod", "title": "Masala nomi", "task": "Aniq sharti", "example_io": "Kirish: ... -> Chiqish: ...", "hint": "Kichik yo'nalish"}},
    {{"num": 5, "level": "Mini-Challenge", "title": "Masala nomi", "task": "Aniq sharti", "example_io": "Kirish: ... -> Chiqish: ...", "hint": "Kichik yo'nalish"}}
  ],
  "quiz": [
    {{"question": "Savol (<250 belgi)?", "options": ["A", "B", "C", "D"], "correct_index": 0, "explanation": "Aniq sababi (<180 belgi)"}}
  ]
}}"""
    return call_gemini_json(prompt)


def render_lesson_html(day: int, lesson: dict, bundle: dict) -> str:
    resources = get_curated_resources(day)

    def render_section(sec: dict, badge_label: str, accent: str) -> str:
        paras = "".join(f"<p>{html.escape(p)}</p>" for p in sec.get("explanation_paragraphs", []))
        examples_html = []
        for ex in sec.get("code_examples", []):
            examples_html.append(
                f"""
                <div class="code-card">
                  <div class="code-title">💻 {html.escape(ex.get('title', 'Misol'))}</div>
                  <pre><code>{html.escape(ex.get('code', ''))}</code></pre>
                  <div class="code-exp">💡 {html.escape(ex.get('explanation', ''))}</div>
                </div>
                """
            )
        return f"""
        <section class="card" style="border-top: 3px solid {accent};">
          <span class="pill" style="color:{accent}; border-color:{accent};">{html.escape(badge_label)}</span>
          <h2>{html.escape(sec.get('heading', ''))}</h2>
          <div class="prose">{paras}</div>
          {''.join(examples_html)}
        </section>
        """

    ex_cards = []
    for ex in bundle.get("exercises", []):
        ex_cards.append(
            f"""
            <div class="ex-card">
              <div class="ex-head">
                <strong>📝 {ex.get('num', '')}-masala: {html.escape(ex.get('title', ''))}</strong>
                <span class="lvl">{html.escape(ex.get('level', ''))}</span>
              </div>
              <p>{html.escape(ex.get('task', ''))}</p>
              <div class="io-box"><code>{html.escape(ex.get('example_io', ''))}</code></div>
              <details>
                <summary>💡 Yo'nalish (Hint) ko'rish</summary>
                <div class="hint-body">{html.escape(ex.get('hint', ''))}</div>
              </details>
            </div>
            """
        )

    res_links = "".join(
        f'<li><a href="{html.escape(r["url"])}" target="_blank" rel="noopener">🔗 {html.escape(r["title"])}</a></li>'
        for r in resources
    )

    quiz_json = json.dumps(bundle.get("quiz", []), ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{day}-kun Darsligi — {html.escape(bundle.get('title', ''))}</title>
<style>
  :root {{
    --bg: #0b1120;
    --card: #162033;
    --border: #293548;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --cyan: #38bdf8;
    --green: #22c55e;
    --purple: #c084fc;
    --amber: #fbbf24;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.7;
    padding: 28px 16px 70px;
  }}
  .wrap {{ max-width: 920px; margin: 0 auto; }}
  .hero {{
    background: linear-gradient(135deg, #162033 0%, #0f172a 100%);
    border: 1px solid var(--cyan);
    border-radius: 16px;
    padding: 26px 28px;
    margin-bottom: 22px;
    box-shadow: 0 12px 30px rgba(56, 189, 248, 0.12);
  }}
  .hero-sub {{ color: var(--cyan); font-weight: 700; font-size: 0.88rem; text-transform: uppercase; letter-spacing: 0.8px; }}
  h1 {{ font-size: 1.75rem; margin: 6px 0 12px; }}
  .ai-box {{
    background: rgba(56, 189, 248, 0.1);
    border-left: 4px solid var(--cyan);
    padding: 12px 16px;
    border-radius: 8px;
    font-size: 0.96rem;
  }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 24px 26px;
    margin-bottom: 22px;
  }}
  .pill {{
    display: inline-block;
    border: 1px solid var(--cyan);
    padding: 2px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 700;
    margin-bottom: 10px;
  }}
  h2 {{ font-size: 1.35rem; margin-bottom: 14px; }}
  .prose p {{ margin-bottom: 12px; color: #e2e8f0; }}
  .code-card {{
    background: #090e1a;
    border: 1px solid var(--border);
    border-radius: 12px;
    margin-top: 16px;
    overflow: hidden;
  }}
  .code-title {{
    background: #111827;
    padding: 8px 16px;
    font-weight: 700;
    font-size: 0.9rem;
    color: var(--cyan);
    border-bottom: 1px solid var(--border);
  }}
  pre {{
    padding: 14px 16px;
    overflow-x: auto;
    font-family: Consolas, 'Cascadia Code', monospace;
    font-size: 0.9rem;
    color: #a5f3fc;
    line-height: 1.55;
  }}
  .code-exp {{
    padding: 10px 16px;
    background: rgba(34, 197, 94, 0.08);
    border-top: 1px solid var(--border);
    font-size: 0.9rem;
    color: #cbd5e1;
  }}
  .ex-card {{
    background: #0f172a;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 14px;
  }}
  .ex-head {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-bottom: 8px; }}
  .lvl {{
    background: rgba(251, 191, 36, 0.15);
    color: var(--amber);
    border: 1px solid rgba(251, 191, 36, 0.4);
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 0.76rem;
    font-weight: 700;
  }}
  .io-box {{
    margin: 10px 0;
    padding: 8px 12px;
    background: #090e1a;
    border-radius: 8px;
    font-family: Consolas, monospace;
    font-size: 0.86rem;
    color: #86efac;
  }}
  details summary {{ cursor: pointer; color: var(--cyan); font-size: 0.88rem; font-weight: 600; }}
  .hint-body {{ margin-top: 8px; color: var(--muted); font-size: 0.9rem; }}
  .res-list {{ list-style: none; display: flex; flex-direction: column; gap: 8px; }}
  .res-list a {{ color: var(--cyan); text-decoration: none; font-weight: 600; }}
  .res-list a:hover {{ text-decoration: underline; }}
  .q-box {{
    background: #0f172a;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    margin-bottom: 14px;
  }}
  .q-title {{ font-weight: 700; margin-bottom: 10px; }}
  .opt-btn {{
    display: block;
    width: 100%;
    text-align: left;
    background: #162033;
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 14px;
    margin-bottom: 8px;
    cursor: pointer;
    font-size: 0.94rem;
    transition: all 0.15s;
  }}
  .opt-btn:hover:not(:disabled) {{ border-color: var(--cyan); }}
  .opt-btn.correct {{ background: rgba(34, 197, 94, 0.22); border-color: var(--green); color: #86efac; font-weight: 700; }}
  .opt-btn.wrong {{ background: rgba(239, 68, 68, 0.22); border-color: #ef4444; color: #fca5a5; }}
  .q-exp {{ display: none; margin-top: 8px; font-size: 0.9rem; color: #bae6fd; padding: 8px 12px; background: rgba(56, 189, 248, 0.1); border-radius: 8px; }}
  .score-banner {{
    margin-top: 14px;
    padding: 14px 18px;
    border-radius: 10px;
    background: rgba(34, 197, 94, 0.16);
    border: 1px solid var(--green);
    font-weight: 700;
    text-align: center;
    display: none;
  }}
</style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div class="hero-sub">🎓 {day}-KUN DARSLIGI • {html.escape(lesson['stage'])}</div>
      <h1>{html.escape(bundle.get('title', f'{day}-kun Darsi'))}</h1>
      <div class="ai-box">
        <strong>🤖 Nega bu mavzu Sun'iy Intellektda muhim?</strong><br/>
        {html.escape(bundle.get('ai_connection', ''))}
      </div>
    </div>

    {render_section(bundle.get('part1', {}), '1-QISM • DASTURLASH VA TEXNOLOGIYA', '#38bdf8')}
    {render_section(bundle.get('part2', {}), '2-QISM • MATEMATIKA VA AMALIYOT', '#c084fc')}

    <section class="card" style="border-top: 3px solid var(--amber);">
      <span class="pill" style="color:var(--amber); border-color:var(--amber);">VS CODE AMALIYOTI</span>
      <h2>✍️ Bugun Yechiladigan 5 ta Masala (<code>{day}-dars.py</code>)</h2>
      <p style="color:var(--muted); margin-bottom:14px;">Ushbu masalalar VS Code'dagi <code>{day}-dars.py</code> faylingizga ham joylandi. Kodni o'sha faylda yozib, yakunda <code>topshirish.bat</code> ni bosing!</p>
      {''.join(ex_cards)}
    </section>

    <section class="card" style="border-top: 3px solid var(--green);">
      <span class="pill" style="color:var(--green); border-color:var(--green);">YAKUNIY SINOV</span>
      <h2>🧠 Mavzuni Mustahkamlash Testi (5 ta savol)</h2>
      <div id="quiz-root"></div>
      <div id="score-box" class="score-banner"></div>
    </section>

    <section class="card">
      <h2>📚 Qo'shimcha Tavsiya Etilgan Bepul Manbalar</h2>
      <ul class="res-list">{res_links}</ul>
    </section>
  </div>

  <script>
    const quizData = {quiz_json};
    const root = document.getElementById('quiz-root');
    const scoreBox = document.getElementById('score-box');
    let answered = 0;
    let score = 0;

    quizData.forEach((q, qIdx) => {{
      const box = document.createElement('div');
      box.className = 'q-box';
      const title = document.createElement('div');
      title.className = 'q-title';
      title.textContent = `${{qIdx + 1}}. ${{q.question}}`;
      box.appendChild(title);

      const exp = document.createElement('div');
      exp.className = 'q-exp';
      exp.textContent = `💡 ${{q.explanation}}`;

      const btns = [];
      (q.options || []).forEach((opt, oIdx) => {{
        const btn = document.createElement('button');
        btn.className = 'opt-btn';
        btn.textContent = opt;
        btn.onclick = () => {{
          btns.forEach(b => b.disabled = true);
          if (oIdx === q.correct_index) {{
            btn.classList.add('correct');
            score++;
          }} else {{
            btn.classList.add('wrong');
            if (btns[q.correct_index]) btns[q.correct_index].classList.add('correct');
          }}
          exp.style.display = 'block';
          answered++;
          if (answered === quizData.length) {{
            scoreBox.style.display = 'block';
            scoreBox.textContent = `🎉 Natijangiz: ${{score}} / ${{quizData.length}} (${{Math.round(score / quizData.length * 100)}}%)! Endi VS Code'dagi masalalarni tugatib, topshirish.bat ni bosing!`;
          }}
        }};
        btns.push(btn);
        box.appendChild(btn);
      }});
      box.appendChild(exp);
      root.appendChild(box);
    }});
  </script>
</body>
</html>
"""


def build_python_exercises_template(day: int, today: str, lesson: dict, bundle: dict | None) -> str:
    header = (
        f"# ======================================================================\n"
        f"# 🎯 {day}-KUN | {lesson['stage']}\n"
        f"# 📅 {lesson['week']} | Sana: {today}\n"
        f"# ======================================================================\n"
        f"# 💻 1-QISM: {lesson['theory']}\n"
        f"# 📐 2-QISM: {lesson['practice']}\n"
        f"# 📖 To'liq darslik va test: {day}-darslik.html faylini brauzerda oching!\n"
        f"# ======================================================================\n\n"
    )
    if not bundle or not bundle.get("exercises"):
        return (
            header
            + "# --- 1-QISM: PYTHON / ASOSIY AMALIYOT ---\n# 1-mashq:\n\n\n# 2-mashq:\n\n\n"
            + "# --- 2-QISM: MATEMATIKA / ALGORITM KODDA ---\n# Formulani yoki tushunchani kod orqali tekshiring:\n\n"
        )

    blocks = [header]
    for ex in bundle["exercises"]:
        num = ex.get("num", "")
        lvl = ex.get("level", "")
        title = ex.get("title", "")
        task = ex.get("task", "").replace("\n", " ")
        ex_io = ex.get("example_io", "").replace("\n", " ")
        blocks.append(
            f"# ----------------------------------------------------------------------\n"
            f"# 📝 {num}-MASALA [{lvl}]: {title}\n"
            f"# Shart: {task}\n"
            f"# Namuna: {ex_io}\n"
            f"# ----------------------------------------------------------------------\n"
            f"# Yechimingizni shu yerga yozing:\n\n\n"
        )
    return "\n".join(blocks)


def ensure_daily_study_materials(day: int, today: str) -> tuple[Path, dict | None]:
    """
    Berilgan kun uchun <bosqich>/<kun>-darslik.html va keshlangan JSON ni yaratadi (yoki mavjudini qaytaradi).
    """
    roadmap = json.loads(ROADMAP_PATH.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    track = progress.get("specialization_track", "C")
    lesson = get_lesson_for_day(roadmap, day, track)
    cur_stage = get_stage_for_day(day)

    stage_folder = ROOT_DIR / f"{cur_stage['num']}-bosqich"
    stage_folder.mkdir(parents=True, exist_ok=True)
    cache_dir = stage_folder / ".darslik_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    cache_json_path = cache_dir / f"{day}-kun.json"
    html_path = stage_folder / f"{day}-darslik.html"

    bundle: dict | None = None
    if cache_json_path.exists():
        try:
            bundle = json.loads(cache_json_path.read_text(encoding="utf-8"))
        except Exception:
            bundle = None

    if bundle is None:
        print(f"🧠 Gemini AI {day}-kun uchun sodda va chuqur darslik, 5 ta masala va test tayyorlamoqda (~10 soniya)...")
        bundle = generate_daily_lesson_bundle(day, lesson)
        cache_json_path.write_text(json.dumps(bundle, ensure_ascii=False, indent=2), encoding="utf-8")

    if not html_path.exists() and bundle is not None:
        html_path.write_text(render_lesson_html(day, lesson, bundle), encoding="utf-8")

    return html_path, bundle


if __name__ == "__main__":
    prog = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    d = prog.get("current_day", 2)
    h_path, b = ensure_daily_study_materials(d, "2026-12-09")
    print(f"✅ Darslik tayyor: {h_path} (savollar: {len((b or {}).get('quiz', []))} ta)")
