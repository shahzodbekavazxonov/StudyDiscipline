#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Discipline & Accountability Telegram Bot (Lokal + GitHub Actions 24/7)
Hech qanday tashqi pip kutubxona talab qilmaydi (Python 3.10+ standart kutubxonasi).
"""

import argparse
import datetime
import hashlib
import html
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
from pathlib import Path

from dashboard_gen import STAGES_META, compute_stage_stats, get_stage_for_day, make_ascii_bar, refresh_all_views
from lesson_gen import build_python_exercises_template, ensure_daily_study_materials
from linkedin_gen import generate_linkedin_card_png, generate_linkedin_post_text

# Loyiha ildiz papkasi va fayllar
TRACKER_DIR = Path(__file__).resolve().parent
ROOT_DIR = TRACKER_DIR.parent
ROADMAP_PATH = TRACKER_DIR / "roadmap.json"
PROGRESS_PATH = TRACKER_DIR / "progress.json"
ENV_PATH = ROOT_DIR / ".env"

# O'zbekiston vaqt mintaqasi (UTC+5) — GitHub Actions (UTC) da ham aniq ishlashi uchun
UZ_TZ = datetime.timezone(datetime.timedelta(hours=5), name="Asia/Tashkent")

STUDY_EXTENSIONS = {".py", ".ipynb", ".sql", ".r", ".jl"}
IGNORED_DIRS = {".git", ".github", "tracker", "__pycache__", ".venv", "venv", "env", ".idea", ".vscode"}
IGNORED_FILES = {".env", ".gitignore", "README.md", "topshirish.bat", "holatim.bat", "boshlash.bat", "dashboard.html"}


def now_uz() -> datetime.datetime:
    return datetime.datetime.now(UZ_TZ)


def today_str() -> str:
    return now_uz().strftime("%Y-%m-%d")


def load_env() -> None:
    """Lokal .env faylidan o'zgaruvchilarni yuklaydi."""
    if not ENV_PATH.exists():
        return
    for raw_line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if path == PROGRESS_PATH:
        try:
            refresh_all_views()
        except Exception as exc:
            print(f"⚠️ Ko'rinishlarni yangilashda xatolik: {exc}")


MAIN_KEYBOARD = {
    "keyboard": [
        [{"text": "▶️ Darsni boshlash"}, {"text": "🧠 Kunlik Test"}],
        [{"text": "📍 Holatim (Bosqich)"}, {"text": "⏱ Fokus (50 daq)"}],
        [{"text": "📚 Bugungi dars"}, {"text": "💼 LinkedIn Post"}],
        [{"text": "❄️ Muzlatish"}, {"text": "✅ Topshirish"}],
    ],
    "resize_keyboard": True,
    "is_persistent": True,
}


def get_lesson_for_day(roadmap: dict, day: int, track: str = "C") -> dict:
    """Berilgan kun (1..228) uchun mos darsni qaytaradi."""
    total = roadmap.get("total_days", 228)
    clamped_day = max(1, min(day, total))
    for item in roadmap.get("lessons", []):
        if item["start_day"] <= clamped_day <= item["end_day"]:
            item_track = item.get("track")
            if item_track is None or item_track == track:
                return item
    return roadmap["lessons"][-1]


def build_progress_bar(completed_count: int, total_days: int, width: int = 15) -> str:
    ratio = min(1.0, max(0.0, completed_count / max(1, total_days)))
    filled = round(ratio * width)
    bar = "█" * filled + "░" * (width - filled)
    pct = ratio * 100
    return f"[{bar}] {pct:.1f}% ({completed_count}/{total_days} kun)"


def tg_api_request(token: str, method: str, payload: dict | None = None) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram API xatosi ({e.code}): {err_body}") from e
    except urllib.error.URLError as e:
        raise RuntimeError(f"Internet / ulanish xatosi: {e}") from e


def send_telegram_message(text: str, with_keyboard: bool = True) -> bool:
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("⚠️ TELEGRAM_BOT_TOKEN yoki TELEGRAM_CHAT_ID topilmadi (.env faylni tekshiring).")
        print("--- Yuborilishi kerak bo'lgan xabar ---")
        print(text)
        print("---------------------------------------")
        return False

    payload: dict = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if with_keyboard:
        payload["reply_markup"] = MAIN_KEYBOARD

    res = tg_api_request(token, "sendMessage", payload)
    if res.get("ok"):
        print("✅ Telegram xabar muvaffaqiyatli yuborildi!")
        return True
    print(f"⚠️ Telegram javobi: {res}")
    return False


def send_telegram_photo(photo_path: Path, caption: str = "") -> bool:
    """Hech qanday tashqi kutubxonasiz multipart/form-data orqali Telegramga PNG rasm yuboradi."""
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id or not photo_path.exists():
        return False

    boundary = f"----AntigravityBoundary{uuid.uuid4().hex}"
    parts: list[bytes] = []

    def add_field(name: str, value: str) -> None:
        parts.append(f"--{boundary}\r\n".encode("utf-8"))
        parts.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        parts.append(f"{value}\r\n".encode("utf-8"))

    add_field("chat_id", chat_id)
    if caption:
        add_field("caption", caption)
        add_field("parse_mode", "HTML")

    parts.append(f"--{boundary}\r\n".encode("utf-8"))
    parts.append(
        f'Content-Disposition: form-data; name="photo"; filename="{photo_path.name}"\r\n'.encode("utf-8")
    )
    parts.append(b"Content-Type: image/png\r\n\r\n")
    parts.append(photo_path.read_bytes())
    parts.append(b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))

    body = b"".join(parts)
    url = f"https://api.telegram.org/bot{token}/sendPhoto"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            return bool(res.get("ok"))
    except Exception as exc:
        print(f"⚠️ Rasm yuborishda xatolik: {exc}")
        return False


def cmd_linkedin(source: str = "local", force: bool = True) -> None:
    if source == "local" and not force:
        pull_if_remote()
    progress = load_json(PROGRESS_PATH)
    today = today_str()

    if not force and progress.get("last_linkedin_date") == today:
        print(f"ℹ️ Bugun ({today}) haftalik LinkedIn post allaqachon yuborilgan.")
        return

    png_path = generate_linkedin_card_png()
    post_text = generate_linkedin_post_text()

    if png_path and png_path.exists():
        send_telegram_photo(
            png_path,
            caption="🖼 <b>LinkedIn 'Build in Public' uchun HD rasm tayyor!</b>\nQuyidagi tayyor matnni nusxalab, shu rasm bilan birga LinkedIn'ga joylang 👇",
        )
    # Matnni alohida toza xabar qilib yuboramiz — bitta bosishda Copy qilish oson bo'ladi!
    if send_telegram_message(html.escape(post_text)):
        if not force:
            progress["last_linkedin_date"] = today
            save_json(PROGRESS_PATH, progress)


TEMPLATE_BOILERPLATE_PREFIXES = (
    "# ====",
    "# ----",
    "# 🎯 ",
    "# 📅 ",
    "# 💻 1-QISM:",
    "# 📐 2-QISM:",
    "# 📖 To'liq darslik",
    "# 📝 ",
    "# Shart:",
    "# Namuna:",
    "# Yechimingizni shu yerga yozing:",
    "# --- 1-QISM:",
    "# --- 2-QISM:",
    "# 1-mashq:",
    "# 2-mashq:",
    "# Formulani yoki tushunchani kod orqali tekshiring:",
)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_file_untouched_or_empty(fpath: Path, starter_hashes: dict[str, str], rel_path: str) -> bool:
    """Fayl bo'sh ekanini yoki shablondan beri ichiga birorta kod yozilmaganini tekshiradi."""
    try:
        if not fpath.exists() or fpath.stat().st_size == 0:
            return True
        if rel_path in starter_hashes and file_sha256(fpath) == starter_hashes[rel_path]:
            return True
        text = fpath.read_text(encoding="utf-8", errors="ignore")
        non_empty = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not non_empty:
            return True
        if all(any(ln.startswith(pref) for pref in TEMPLATE_BOILERPLATE_PREFIXES) for ln in non_empty):
            return True
        return False
    except OSError:
        return True


def detect_today_work(target_date: str, source: str = "local") -> list[str]:
    """
    Bugungi sanada (Asia/Tashkent bo'yicha) yaratilgan yoki o'zgartirilgan
    dars fayllarini tekshiradi.
    - Lokal rejimda: ham lokal fayl tizimi (mtime), ham git tarixi tekshiriladi.
    - GitHub Actions rejimida (source == "github"): FAQAT git commit tarixi tekshiriladi!
      (Chunki actions/checkout barcha eski fayllarning mtime vaqtini hozirgi vaqtga o'zgartirib qo'yadi.)
    Bo'sh shablon (hali kod yozilmagan starter fayl) hisobga olinmaydi!
    """
    found: set[str] = set()
    starter_hashes: dict[str, str] = {}
    if PROGRESS_PATH.exists():
        try:
            starter_hashes = load_json(PROGRESS_PATH).get("starter_hashes", {})
        except Exception:
            starter_hashes = {}

    # 1. Lokal fayl tizimi bo'yicha tekshirish (FAQAT lokal rejimda! GitHub runner'da checkout barcha fayllar mtime'ini yangilaydi)
    if source != "github":
        for root, dirs, files in os.walk(ROOT_DIR):
            dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
            for fname in files:
                if fname in IGNORED_FILES:
                    continue
                fpath = Path(root) / fname
                if fpath.suffix.lower() not in STUDY_EXTENSIONS:
                    continue
                try:
                    mtime = datetime.datetime.fromtimestamp(fpath.stat().st_mtime, tz=UZ_TZ)
                    if mtime.strftime("%Y-%m-%d") == target_date:
                        rel = fpath.relative_to(ROOT_DIR).as_posix()
                        if is_file_untouched_or_empty(fpath, starter_hashes, rel):
                            continue
                        found.add(rel)
                except OSError:
                    continue

    # 2. Git commitlar bo'yicha tekshirish (GitHub Actions uchun asosiy manba)
    if (ROOT_DIR / ".git").exists():
        try:
            proc = subprocess.run(
                [
                    "git",
                    "log",
                    "--no-merges",
                    f"--since={target_date}T00:00:00+05:00",
                    f"--until={target_date}T23:59:59+05:00",
                    "--name-only",
                    "--pretty=format:",
                ],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    rel = line.strip().replace("\\", "/")
                    if not rel:
                        continue
                    parts = Path(rel).parts
                    if parts and parts[0] in IGNORED_DIRS:
                        continue
                    if Path(rel).name in IGNORED_FILES:
                        continue
                    if Path(rel).suffix.lower() in STUDY_EXTENSIONS:
                        local_p = ROOT_DIR / rel
                        if local_p.exists() and is_file_untouched_or_empty(local_p, starter_hashes, rel):
                            continue
                        found.add(rel)
        except OSError:
            pass

    return sorted(found)


def _is_rebase_in_progress() -> bool:
    git_dir = ROOT_DIR / ".git"
    return (git_dir / "rebase-merge").exists() or (git_dir / "rebase-apply").exists()


def pull_if_remote() -> bool:
    """GitHub Actions bilan sinxron bo'lishi uchun remote'dan oxirgi holatni tortib oladi."""
    if not (ROOT_DIR / ".git").exists():
        return True
    try:
        if _is_rebase_in_progress():
            subprocess.run(["git", "rebase", "--abort"], cwd=ROOT_DIR, capture_output=True, check=False)

        remote_proc = subprocess.run(["git", "remote"], cwd=ROOT_DIR, capture_output=True, text=True, check=False)
        if not remote_proc.stdout.strip():
            return True

        env = os.environ.copy()
        env["GIT_EDITOR"] = "true"
        pull_proc = subprocess.run(
            ["git", "pull", "--rebase", "--autostash"],
            cwd=ROOT_DIR,
            capture_output=True,
            text=True,
            timeout=25,
            env=env,
            check=False,
        )
        if pull_proc.returncode != 0:
            if _is_rebase_in_progress():
                subprocess.run(["git", "rebase", "--abort"], cwd=ROOT_DIR, capture_output=True, check=False)
            print("⚠️ GitHub'dan yangilanishni tortishda konflikt chiqdi (rebase bekor qilindi).")
            return False
        return True
    except (OSError, subprocess.TimeoutExpired):
        return False


def run_git_sync(commit_message: str, files_to_add: list[str] | None = None) -> bool:
    """Agar git va remote ulangan bo'lsa, o'zgarishlarni commit va push qiladi."""
    if not (ROOT_DIR / ".git").exists():
        return False
    try:
        if files_to_add:
            subprocess.run(["git", "add", *files_to_add], cwd=ROOT_DIR, check=False)
        else:
            subprocess.run(["git", "add", "-A"], cwd=ROOT_DIR, check=False)

        status_proc = subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT_DIR, capture_output=True, text=True, check=False
        )
        if not status_proc.stdout.strip():
            return False

        commit_proc = subprocess.run(["git", "commit", "-m", commit_message], cwd=ROOT_DIR, check=False)
        if commit_proc.returncode != 0:
            return False
        remote_proc = subprocess.run(["git", "remote"], cwd=ROOT_DIR, capture_output=True, text=True, check=False)
        if remote_proc.stdout.strip():
            if not pull_if_remote():
                print("⚠️ Push bekor qilindi: avval GitHub bilan sinxronizatsiyani tekshiring.")
                return False
            push_proc = subprocess.run(["git", "push"], cwd=ROOT_DIR, check=False)
            return push_proc.returncode == 0
        return True
    except OSError:
        return False


def _open_in_vscode(file_path: Path) -> bool:
    try:
        subprocess.Popen(
            ["cmd", "/c", "code", str(ROOT_DIR), str(file_path)],
            cwd=ROOT_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except OSError:
        return False


def _open_in_browser(html_path: Path) -> bool:
    try:
        if html_path.exists():
            webbrowser.open(html_path.resolve().as_uri())
            return True
    except Exception:
        pass
    return False


def send_telegram_quiz_polls(day: int | None = None) -> int:
    """Berilgan kun mavzusi bo'yicha 5 ta lampochkali Telegram Quiz Poll yuboradi."""
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("⚠️ TELEGRAM_BOT_TOKEN yoki TELEGRAM_CHAT_ID topilmadi.")
        return 0

    progress = load_json(PROGRESS_PATH)
    today = today_str()
    if day is not None:
        target_day = day
    elif progress.get("last_completed_date") == today:
        completed = progress.get("completed_days", [])
        target_day = completed[-1]["day"] if completed else max(1, progress.get("current_day", 2) - 1)
    else:
        target_day = progress.get("current_day", 1)
    _, bundle = ensure_daily_study_materials(target_day, today_str())
    quiz_list = (bundle or {}).get("quiz", [])
    if not quiz_list:
        return 0

    send_telegram_message(
        f"🧠 <b>{target_day}-KUN MAVZUSI BO'YICHA VIKTORINA ({len(quiz_list)} ta savol)</b>\n"
        f"Variantni belgilang — izohini ko'rish uchun tepada chiqadigan 💡 lampochkani bosing:"
    )

    sent_count = 0
    for idx, q in enumerate(quiz_list[:5], start=1):
        question_txt = f"[{idx}/{min(5, len(quiz_list))}] {q.get('question', '')}"[:295]
        raw_opts = q.get("options", [])[:4]
        if len(raw_opts) < 2:
            continue
        options_payload = [{"text": str(opt)[:98]} for opt in raw_opts]
        correct_id = max(0, min(len(options_payload) - 1, int(q.get("correct_index", 0))))
        explanation = str(q.get("explanation", ""))[:195]

        res = tg_api_request(
            token,
            "sendPoll",
            {
                "chat_id": chat_id,
                "question": question_txt,
                "options": options_payload,
                "is_anonymous": False,
                "type": "quiz",
                "correct_option_id": correct_id,
                "explanation": explanation,
            },
        )
        if res.get("ok"):
            sent_count += 1
    return sent_count


def start_lesson_template(open_vscode: bool = True, open_browser: bool = True) -> tuple[str, bool, str]:
    """
    Bugungi kun uchun AI Darslik (<kun>-darslik.html) + 5 ta masalali Python faylni (<kun>-dars.py) yaratib,
    brauzer va VS Code'da bir vaqtda ochadi.
    """
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    today = today_str()
    day = progress.get("current_day", 1)
    track = progress.get("specialization_track", "C")
    lesson = get_lesson_for_day(roadmap, day, track)
    cur_stage = get_stage_for_day(day)

    # 1-HIMOYA: Bir kunda faqat bitta dars!
    if progress.get("last_completed_date") == today:
        completed_list = progress.get("completed_days", [])
        last_entry = completed_list[-1] if completed_list else {}
        done_day = last_entry.get("day", max(1, day - 1))
        done_files = ", ".join(last_entry.get("files", [])) or f"{done_day}-kun"
        msg = (
            f"⛔ <b>BIR KUNDA FAQAT BITTA DARS BO'LADI!</b>\n\n"
            f"✅ Siz bugungi normani allaqachon bajargansiz (<b>{done_day}-kun</b>: <code>{html.escape(done_files)}</code>).\n"
            f"🔥 Joriy Streak: <b>{progress.get('streak', 1)} kun</b>\n\n"
            f"📅 Navbatdagi <b>{day}-kun</b> darsi ertaga ochiladi — miyani zo'riqtirmasdan har kuni barqaror ketamiz!"
        )
        return "", False, msg

    stage_folder = ROOT_DIR / f"{cur_stage['num']}-bosqich"
    stage_folder.mkdir(parents=True, exist_ok=True)
    file_path = stage_folder / f"{day}-dars.py"
    rel_path = file_path.relative_to(ROOT_DIR).as_posix()
    starter_hashes = progress.get("starter_hashes", {})

    # AI Darslik va 5 ta masalani tayyorlash (keshlangan bo'lsa 0.05 soniyada ochiladi)
    html_path: Path | None = None
    bundle: dict | None = None
    try:
        html_path, bundle = ensure_daily_study_materials(day, today)
    except Exception as exc:
        print(f"⚠️ AI Darslik generatsiyasida xato (oddiy shablon ishlatiladi): {exc}")

    # 2-HIMOYA: Ikkinchi marta bosilganda yangi fayl ochib yubormaslik va bo'shligini tekshirish!
    if file_path.exists():
        if open_browser and html_path:
            _open_in_browser(html_path)
        vscode_opened = _open_in_vscode(file_path) if open_vscode else False
        vs_note = " (Darslik brauzerda, kod VS Code'da qayta ochildi)" if vscode_opened else ""

        if is_file_untouched_or_empty(file_path, starter_hashes, rel_path):
            msg = (
                f"⚠️ <b>YANGI FAYL OCHILMADI — OLDINGI FAYL HALI BO'SH!</b>\n\n"
                f"📄 <code>{html.escape(rel_path)}</code> allaqachon yaratilgan{vs_note}, "
                f"lekin ichidagi masalalarga hali yechim yozilmagan.\n\n"
                f"📖 Brauzerda ochilgan darslikni o'qib, 5 ta masalani yeching va <b><code>✅ Topshirish</code></b> bosing!"
            )
        else:
            msg = (
                f"📝 <b>BIR KUNDA BITTA DARS: JORIY FAYLINGIZ OCHILDI!</b>\n\n"
                f"📄 Siz allaqachon <code>{html.escape(rel_path)}</code> ustida ishlayapsiz{vs_note} "
                f"(yangi fayl ochilmadi, yozgan kodingiz o'z joyida).\n\n"
                f"✅ Darsni tugatgan bo'lsangiz, <b><code>✅ Topshirish</code></b> tugmasini bosing!"
            )
        return rel_path, False, msg

    # 3-HOLAT: Bugun hali fayl ochilmagan -> 5 ta amaliy masalali shablon yaratamiz
    template = build_python_exercises_template(day, today, lesson, bundle)
    file_path.write_text(template, encoding="utf-8")
    progress.setdefault("starter_hashes", {})[rel_path] = file_sha256(file_path)
    save_json(PROGRESS_PATH, progress)

    browser_opened = _open_in_browser(html_path) if (open_browser and html_path) else False
    vscode_opened = _open_in_vscode(file_path) if open_vscode else False
    darslik_rel = html_path.relative_to(ROOT_DIR).as_posix() if html_path else ""

    msg = (
        f"🎓 <b>{day}-KUN DARSLIGI VA MASALALARI TAYYOR!</b>\n\n"
        f"📖 <b>Darslik va Test:</b> <code>{html.escape(darslik_rel)}</code> {'(Brauzerda ochildi!)' if browser_opened else ''}\n"
        f"💻 <b>5 ta Amaliy Masala:</b> <code>{html.escape(rel_path)}</code> {'(VS Code-da ochildi!)' if vscode_opened else ''}\n\n"
        f"1️⃣ Avval brauzerdagi darslikni o'qib, pastidagi 5 ta testni ishlang;\n"
        f"2️⃣ So'ng VS Code'da 5 ta masalani kodda yozib saqlang (<code>Ctrl+S</code>);\n"
        f"3️⃣ Yakunda <code>topshirish.bat</code> (yoki Telegramda <code>🧠 Kunlik Test</code>) ni bosing!"
    )
    return rel_path, True, msg


def apply_streak_freeze() -> str:
    """Bugun uchun 1 ta Streak Freeze ishlatib, streakni kuyishdan saqlaydi."""
    progress = load_json(PROGRESS_PATH)
    today = today_str()

    if progress.get("last_completed_date") == today:
        return "✅ <b>Bugun dars allaqachon bajarilgan!</b> Muzlatish sarflashga hojat yo'q. 🔥"

    frozen_dates: list[str] = progress.setdefault("frozen_dates", [])
    if today in frozen_dates:
        return (
            f"❄️ <b>Bugun ({today}) uchun Muzlatish allaqachon yoqilgan!</b>\n"
            f"🔥 Streakingiz ({progress.get('streak', 0)} kun) himoyalangan. Qolgan himoyalar: {progress.get('streak_freezes', 0)} ta."
        )

    freezes = progress.get("streak_freezes", 0)
    if freezes <= 0:
        return (
            "⚠️ <b>Sizda hozircha bo'sh ❄️ Muzlatish qolmagan!</b>\n\n"
            "💡 Har <b>7 kun uzluksiz</b> dars topshirganingizda +1 ta ❄️ Muzlatish bonus beriladi."
        )

    progress["streak_freezes"] = freezes - 1
    frozen_dates.append(today)
    save_json(PROGRESS_PATH, progress)
    return (
        f"❄️ <b>STREAK FREEZE YOQILDI! ({today})</b>\n\n"
        f"🛡 <b>{progress.get('streak', 0)} kunlik</b> streakingiz bugun kuyib ketmaydi va kechki 22:00 ogohlantirishi bezovta qilmaydi.\n"
        f"❄️ Qolgan muzlatishlar: <b>{progress['streak_freezes']} ta</b>\n\n"
        f"<i>(Agar bugun vaqt topib kod yozib topshirsangiz, muzlatishingiz avtomatik qaytarib beriladi!)</i>"
    )


def mark_today_completed(progress: dict, roadmap: dict, files: list[str]) -> tuple[int, str]:
    """Bugungi darsni bajarildi deb belgilaydi va hisobot matnini qaytaradi."""
    today = today_str()
    current_day = progress.get("current_day", 1)
    last_done = progress.get("last_completed_date", "")
    extra_notes: list[str] = []

    if last_done == today:
        done_day = max(1, current_day - 1)
    else:
        done_day = current_day
        frozen_dates: list[str] = progress.setdefault("frozen_dates", [])

        # Agar bugun oldinroq Freeze bosib, keyin baribir dars qilgan bo'lsa — Freeze'ni qaytarib beramiz!
        if today in frozen_dates:
            frozen_dates.remove(today)
            progress["streak_freezes"] = progress.get("streak_freezes", 0) + 1
            extra_notes.append("♻️ Bugun baribir dars qilganingiz uchun <b>+1 ❄️ Muzlatish</b> qaytarib berildi!")

        # Kecha (yoki muzlatilgan kunlar orqali) uzluksizlikni tekshiramiz
        check_d = now_uz().date() - datetime.timedelta(days=1)
        while check_d.strftime("%Y-%m-%d") in frozen_dates:
            check_d -= datetime.timedelta(days=1)

        expected_prev = check_d.strftime("%Y-%m-%d")
        one_missed_prev = (check_d - datetime.timedelta(days=1)).strftime("%Y-%m-%d")

        if last_done == expected_prev:
            progress["streak"] = progress.get("streak", 0) + 1
        elif last_done == one_missed_prev and progress.get("streak_freezes", 0) > 0:
            # Kecha unutib qoldirilgan 1 kun uchun avtomatik himoya!
            missed_str = check_d.strftime("%Y-%m-%d")
            progress["streak_freezes"] -= 1
            frozen_dates.append(missed_str)
            progress["streak"] = progress.get("streak", 0) + 1
            extra_notes.append(
                f"🛡 Kechagi ({missed_str}) uzilish uchun <b>1 ta ❄️ Muzlatish</b> avtomatik ishlatildi va streakingiz saqlab qolindi!"
            )
        else:
            progress["streak"] = 1

        # Har 7 kunlik uzluksiz streak uchun +1 Freeze sovg'a!
        if progress["streak"] > 0 and progress["streak"] % 7 == 0:
            progress["streak_freezes"] = progress.get("streak_freezes", 0) + 1
            extra_notes.append(
                f"🎁 <b>7 kunlik uzluksiz intizom bonusi:</b> Sizga <b>+1 ❄️ Streak Freeze</b> taqdim etildi! (Jami: {progress['streak_freezes']} ta)"
            )

        progress["longest_streak"] = max(progress.get("longest_streak", 1), progress["streak"])
        progress["last_completed_date"] = today
        progress.setdefault("completed_days", []).append(
            {
                "day": done_day,
                "date": today,
                "files": files,
            }
        )
        progress["current_day"] = min(roadmap.get("total_days", 228), done_day + 1)

    lesson = get_lesson_for_day(roadmap, done_day, progress.get("specialization_track", "C"))
    completed_count = len(progress.get("completed_days", []))
    bar = build_progress_bar(completed_count, roadmap.get("total_days", 228))
    files_str = ", ".join(f"<code>{html.escape(f)}</code>" for f in files) if files else "<i>qo'lda tasdiqlandi</i>"
    notes_block = ("\n\n" + "\n".join(extra_notes)) if extra_notes else ""

    msg = (
        f"✅ <b>BARAKALLA! {done_day}-kun vazifasi bajarildi!</b>\n\n"
        f"📌 <b>Bosqich:</b> {html.escape(lesson['stage'])}\n"
        f"📂 <b>Bugungi kod:</b> {files_str}\n"
        f"🔥 <b>Streak:</b> {progress['streak']} kun uzluksiz (Rekord: {progress['longest_streak']} kun) | ❄️ {progress.get('streak_freezes', 0)} ta\n"
        f"📊 <b>Umumiy progress:</b>\n<code>{bar}</code>{notes_block}\n\n"
        f"🚀 Ertaga <b>{progress['current_day']}-kun</b> mavzusiga o'tamiz. Yaxshi dam oling!"
    )
    return done_day, msg


def cmd_remind(source: str, force: bool) -> None:
    if source == "github" and not force:
        uz_hour = now_uz().hour
        if uz_hour < 8 or uz_hour >= 22:
            print(f"ℹ️ GitHub cron kechikib tunda ({uz_hour:02d}:xx) ishga tushdi — eslatma o'tkazib yuborildi.")
            return
    if source == "local":
        pull_if_remote()
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    today = today_str()

    if progress.get("last_completed_date") == today and not force:
        print(f"ℹ️ Bugun ({today}) dars allaqachon bajarilgan. Eslatma shart emas.")
        return

    if progress.get("last_reminded_date") == today and not force:
        print(f"ℹ️ Bugun ({today}) eslatma allaqachon yuborilgan.")
        return

    day = progress.get("current_day", 1)
    track = progress.get("specialization_track", "C")
    lesson = get_lesson_for_day(roadmap, day, track)
    completed_count = len(progress.get("completed_days", []))
    bar = build_progress_bar(completed_count, roadmap.get("total_days", 228))

    if lesson["start_day"] == lesson["end_day"]:
        day_label = f"{day}-kun"
    else:
        part = day - lesson["start_day"] + 1
        total_parts = lesson["end_day"] - lesson["start_day"] + 1
        day_label = f"{day}-kun ({lesson['start_day']}–{lesson['end_day']}-kunlar bloki, {part}/{total_parts}-qism)"

    rules = roadmap.get("golden_rules", [])
    rule = rules[day % len(rules)] if rules else ""

    check_time = progress.get("schedule", {}).get("check_time", "22:00")
    msg = (
        f"🎯 <b>KUNLIK DARS VAQTI KELDI! ({html.escape(day_label)})</b>\n\n"
        f"🏛 <b>{html.escape(lesson['stage'])}</b>\n"
        f"📅 <i>{html.escape(lesson['week'])}</i>\n\n"
        f"💻 <b>1-qism:</b>\n{html.escape(lesson['theory'])}\n\n"
        f"📐 <b>2-qism:</b>\n{html.escape(lesson['practice'])}\n\n"
        f"🔥 <b>Joriy Streak:</b> {progress.get('streak', 0)} kun\n"
        f"📊 <code>{bar}</code>\n\n"
        f"💡 <i>Oltin qoida: {html.escape(rule)}</i>\n\n"
        f"⏰ <b>Soat {html.escape(check_time)} da</b> kodingiz avtomatik tekshiriladi. Hoziroq VS Code'ni oching!"
    )

    if send_telegram_message(msg):
        progress["last_reminded_date"] = today
        save_json(PROGRESS_PATH, progress)


def cmd_check(source: str, auto_push: bool, force: bool) -> None:
    if source == "github" and not force:
        uz_hour = now_uz().hour
        if uz_hour < 18:
            print(
                f"ℹ️ GitHub kechki tekshiruvi kechikib yarim tundan keyin ({uz_hour:02d}:xx Toshkent) ishga tushdi — "
                f"yangi kunni buzmaslik uchun o'tkazib yuborildi."
            )
            return
    if source == "local":
        pull_if_remote()
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    today = today_str()

    if progress.get("last_completed_date") == today and not force:
        print(f"✅ Bugun ({today}) dars allaqachon tasdiqlangan!")
        return

    files = detect_today_work(today, source=source)
    if files:
        done_day, msg = mark_today_completed(progress, roadmap, files)
        save_json(PROGRESS_PATH, progress)
        send_telegram_message(msg)
        if auto_push:
            pushed = run_git_sync(f"Day {done_day} completed: {', '.join(files)}")
            if pushed:
                print("☁️ O'zgarishlar GitHub'ga avtomatik yuklandi!")
        return

    # Agar bugun Streak Freeze yoqilgan bo'lsa — kechki jazo/ogohlantirish yubormaymiz
    if today in progress.get("frozen_dates", []) and not force:
        print(f"❄️ Bugun ({today}) Streak Freeze yoqilgan — ogohlantirish yuborilmadi.")
        return

    # Kod topilmadi -> Ogohlantirish yuboramiz!
    if progress.get("last_warned_date") == today and not force:
        print(f"ℹ️ Bugun ({today}) kechki ogohlantirish allaqachon yuborilgan.")
        return

    day = progress.get("current_day", 1)
    lesson = get_lesson_for_day(roadmap, day, progress.get("specialization_track", "C"))
    streak = progress.get("streak", 0)

    source_hint = (
        "GitHub'da bugungi commit ko'rinmayapti (agar lokalda yozgan bo'lsangiz <code>topshirish.bat</code> ni ishga tushiring)."
        if source == "github"
        else "Lokal papkangizda bugun yangi <code>.py</code> yoki <code>.ipynb</code> fayl topilmadi."
    )

    msg = (
        f"🚨 <b>KECHKI NAZORAT: BUGUNGI DARS BAJARILMADI!</b>\n\n"
        f"⚠️ {source_hint}\n\n"
        f"🔥 <b>Xavf ostidagi Streak:</b> {streak} kun!\n"
        f"📌 <b>Bugungi vazifa ({day}-kun):</b>\n"
        f"• {html.escape(lesson['theory'])}\n"
        f"• {html.escape(lesson['practice'])}\n\n"
        f"💪 Discipline — bu kayfiyat yo'q paytda ham harakat qilish! "
        f"Uxlashdan oldin kamida <b>30–60 daqiqa</b> kod yozing va <code>topshirish.bat</code> ni bosing!"
    )

    if send_telegram_message(msg):
        progress["last_warned_date"] = today
        save_json(PROGRESS_PATH, progress)


def cmd_done(auto_push: bool) -> None:
    pull_if_remote()
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    today = today_str()

    if progress.get("last_completed_date") == today:
        print(f"✅ Bugun ({today}) dars allaqachon bajarilgan deb belgilangan!")
        return

    files = detect_today_work(today)
    done_day, msg = mark_today_completed(progress, roadmap, files)
    save_json(PROGRESS_PATH, progress)
    print(f"🎉 {done_day}-kun muvaffaqiyatli yakunlandi! Streak: {progress['streak']} kun.")
    send_telegram_message(msg)

    if auto_push:
        if run_git_sync(f"Day {done_day} completed"):
            print("☁️ Kodlaringiz va progress GitHub'ga yuklandi!")


def cmd_status() -> None:
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    today = today_str()
    day = progress.get("current_day", 1)
    lesson = get_lesson_for_day(roadmap, day, progress.get("specialization_track", "C"))
    files = detect_today_work(today)
    completed_count = len(progress.get("completed_days", []))
    bar = build_progress_bar(completed_count, roadmap.get("total_days", 228))

    print("=" * 60)
    print(f"👤 O'quvchi: {progress.get('student_name', 'Shahzod')} | Sana: {today}")
    print(f"🔥 Streak: {progress.get('streak', 0)} kun (Rekord: {progress.get('longest_streak', 0)} kun)")
    print(f"📊 Progress: {bar}")
    print("-" * 60)
    print(f"🎯 Navbatdagi dars: {day}-kun")
    print(f"   Bosqich : {lesson['stage']}")
    print(f"   Hafta   : {lesson['week']}")
    print(f"   1-qism  : {lesson['theory']}")
    print(f"   2-qism  : {lesson['practice']}")
    print("-" * 60)
    if progress.get("last_completed_date") == today:
        print("✅ Bugungi holat: BAJARILGAN")
    elif files:
        print(f"📝 Bugun yozilgan fayllar topildi: {', '.join(files)} (Tasdiqlash uchun --done bering)")
    else:
        print("⏳ Bugungi holat: Hali kod yozilmadi")
    print("=" * 60)


def cmd_setup(token_arg: str | None) -> None:
    """Bot tokenini tekshiradi, oxirgi /start xabaridan CHAT_ID ni avtomatik topadi va .env ga yozadi."""
    load_env()
    token = (token_arg or os.environ.get("TELEGRAM_BOT_TOKEN", "")).strip()
    if not token:
        print("❌ Bot token berilmadi! Ishlatish: python tracker/discipline_bot.py --setup <BOT_TOKEN>")
        sys.exit(1)

    me = tg_api_request(token, "getMe")
    if not me.get("ok"):
        print(f"❌ Token noto'g'ri: {me}")
        sys.exit(1)

    bot_username = me["result"].get("username", "bot")
    print(f"🤖 Bot topildi: @{bot_username}")

    updates = tg_api_request(token, "getUpdates")
    results = updates.get("result", [])
    chat_id = None
    user_name = "Shahzod"

    for upd in reversed(results):
        msg = upd.get("message") or upd.get("edited_message") or {}
        chat = msg.get("chat") or {}
        if chat.get("id"):
            chat_id = str(chat["id"])
            user_name = chat.get("first_name") or user_name
            break

    if not chat_id:
        print(f"⚠️ Hali botga xabar yozilmadi! Telegramda @{bot_username} ga kirib /start bosing va qayta urinib ko'ring.")
        sys.exit(2)

    env_content = (
        f"TELEGRAM_BOT_TOKEN={token}\n"
        f"TELEGRAM_CHAT_ID={chat_id}\n"
    )
    ENV_PATH.write_text(env_content, encoding="utf-8")
    os.environ["TELEGRAM_BOT_TOKEN"] = token
    os.environ["TELEGRAM_CHAT_ID"] = chat_id

    print(f"✅ Chat ID topildi ({chat_id}) va .env faylga saqlandi!")

    welcome = (
        f"🎉 <b>Salom, {html.escape(user_name)}! Discipline Bot muvaffaqiyatli ulandi!</b>\n\n"
        f"✅ 1-kun (<code>1-bosqich/1-dars.py</code>) bajarilgan deb qayd etildi (🔥 Streak: 1 kun).\n"
        f"📅 Ertaga <b>2-kun</b> mavzusidan davom etamiz.\n\n"
        f"⏰ <b>Kunlik tartib:</b>\n"
        f"• <b>13:00 (1:00 PM)</b> — Bugungi dars rejasi yuboriladi\n"
        f"• <b>22:00 (10:00 PM)</b> — Kod yozganingiz tekshiriladi (yozilmagan bo'lsa ogohlantirish keladi!)"
    )
    send_telegram_message(welcome)


def build_holat_html() -> str:
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    today = today_str()
    current_day = progress.get("current_day", 1)
    track = progress.get("specialization_track", "C")
    lesson = get_lesson_for_day(roadmap, current_day, track)
    cur_stage = get_stage_for_day(current_day)
    stage_stats = compute_stage_stats(progress)
    completed_count = len(progress.get("completed_days", []))
    total_days = roadmap.get("total_days", 228)
    overall_bar = build_progress_bar(completed_count, total_days)

    day_in_stage = current_day - cur_stage["start"] + 1
    stage_len = cur_stage["end"] - cur_stage["start"] + 1
    files_today = detect_today_work(today)

    if progress.get("last_completed_date") == today:
        today_badge = "✅ Bugungi reja BAJARILGAN"
    elif today in progress.get("frozen_dates", []):
        today_badge = "❄️ Bugun Muzlatish (Freeze) yoqilgan"
    elif files_today:
        today_badge = f"📝 Kod yozilgan (<code>{html.escape(', '.join(files_today))}</code>) — tasdiqlash kutilmoqda"
    else:
        today_badge = "⏳ Bugun hali kod yozilmadi"

    focus_mins = progress.get("total_focus_minutes", 0)
    focus_sess = progress.get("focus_sessions_completed", 0)

    stage_lines = []
    for st in stage_stats:
        mini_bar = make_ascii_bar(st["pct"], 8)
        if st["state"] == "current":
            stage_lines.append(
                f"🟢 <b>{st['num']}-bosqich:</b> <code>{mini_bar}</code> <b>{st['done']}/{st['total']}</b> 👈 <i>(Hozir shu yerdasiz)</i>"
            )
        elif st["state"] == "done":
            stage_lines.append(f"✅ <b>{st['num']}-bosqich:</b> <code>{mini_bar}</code> {st['done']}/{st['total']}")
        else:
            stage_lines.append(f"⚪ {st['num']}-bosqich: <code>{mini_bar}</code> {st['done']}/{st['total']}")

    stages_block = "\n".join(stage_lines)
    return (
        f"📍 <b>HOZIRGI MANZILINGIZ VA HOLATINGIZ</b>\n\n"
        f"🏛 <b>Bosqich:</b> {html.escape(cur_stage['name'])}\n"
        f"   └ <i>Bosqichning <b>{day_in_stage}/{stage_len}</b>-kuni (qoldi: {stage_len - day_in_stage + 1} kun)</i>\n"
        f"📅 <b>Hafta:</b> {html.escape(lesson['week'])}\n"
        f"🎯 <b>Umumiy kun:</b> <b>{current_day}-kun</b> / {total_days}\n"
        f"🔥 <b>Streak:</b> {progress.get('streak', 0)} kun (Rekord: {progress.get('longest_streak', 0)} kun) | ❄️ <b>Himoya:</b> {progress.get('streak_freezes', 1)} ta\n"
        f"⏱ <b>Fokus vaqti:</b> {focus_mins / 60:.1f} soat ({focus_sess} ta Pomodoro)\n"
        f"📌 <b>Bugungi holat:</b> {today_badge}\n\n"
        f"📊 <b>Bosqichlar bo'yicha xarita:</b>\n"
        f"{stages_block}\n\n"
        f"📈 <b>Umumiy:</b> <code>{overall_bar}</code>"
    )


def build_bugun_html() -> str:
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    day = progress.get("current_day", 1)
    track = progress.get("specialization_track", "C")
    lesson = get_lesson_for_day(roadmap, day, track)
    cur_stage = get_stage_for_day(day)
    return (
        f"📚 <b>NAVBATDAGI DARS: {day}-KUN / 228</b>\n\n"
        f"🏛 <b>{html.escape(cur_stage['name'])}</b>\n"
        f"📅 <i>{html.escape(lesson['week'])}</i>\n\n"
        f"💻 <b>1-qism:</b>\n{html.escape(lesson['theory'])}\n\n"
        f"📐 <b>2-qism:</b>\n{html.escape(lesson['practice'])}"
    )


def build_reja_html() -> str:
    progress = load_json(PROGRESS_PATH)
    current_day = progress.get("current_day", 1)
    track = progress.get("specialization_track", "C")
    track_names = {
        "A": "A — Data Scientist (Biznes Tahlil va Statistika)",
        "B": "B — ML Engineer / MLOps",
        "C": "C — AI Programmer / GenAI & LLM",
    }
    lines = ["🗺 <b>TO'LIQ 6 BOSQICHLI YO'L XARITASI</b>\n"]
    for st in compute_stage_stats(progress):
        pointer = " 👈 <b>HOZIR SHU YERDASIZ</b>" if st["state"] == "current" else ""
        icon = "🟢" if st["state"] == "current" else ("✅" if st["state"] == "done" else "⚪")
        lines.append(
            f"{icon} <b>{html.escape(st['name'])}</b>\n"
            f"   Kunlar: <code>{st['start']}–{st['end']}</code> | Bajarildi: <b>{st['done']}/{st['total']}</b>{pointer}\n"
        )
    lines.append(
        f"♾ <b>6-bosqich: Portfolio, Kaggle va Ishga tayyorgarlik</b> (Doimiy)\n\n"
        f"🎯 <i>5-bosqich uchun tanlangan yo'nalish: {html.escape(track_names.get(track, track))}</i>"
    )
    return "\n".join(lines)


def register_bot_commands(token: str) -> None:
    try:
        tg_api_request(
            token,
            "setMyCommands",
            {
                "commands": [
                    {"command": "boshlash", "description": "▶️ Bugungi darslik (HTML) va 5 ta masalani ochish"},
                    {"command": "test", "description": "🧠 Bugungi mavzudan 5 ta lampochkali Viktorina"},
                    {"command": "darslik", "description": "📖 Telefonda o'qish uchun qisqa konspekt"},
                    {"command": "fokus", "description": "⏱ 50 daqiqalik Pomodoro fokus taymer"},
                    {"command": "stop_fokus", "description": "🛑 Aktiv fokus taymerni to'xtatish"},
                    {"command": "holat", "description": "📍 Hozir qaysi bosqich va kundaman?"},
                    {"command": "bugun", "description": "📚 Navbatdagi dars mavzusi"},
                    {"command": "linkedin", "description": "💼 LinkedIn uchun post matni va HD rasm"},
                    {"command": "reja", "description": "🗺 Barcha 6 bosqich xaritasi"},
                    {"command": "freeze", "description": "❄️ Bugun dam olish (Streak Freeze)"},
                    {"command": "bajarildi", "description": "✅ Bugungi darsni topshirish"},
                ]
            },
        )
    except Exception as exc:
        print(f"⚠️ Buyruqlar menyusini o'rnatishda xato: {exc}")


def cmd_listen() -> None:
    """Telegram xabar va tugmalariga 24/7 (kompyuter yoniqligida) javob beruvchi fon xizmati."""
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    allowed_chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not allowed_chat_id:
        print("❌ .env ichida TELEGRAM_BOT_TOKEN yoki TELEGRAM_CHAT_ID yo'q.")
        sys.exit(1)

    # Bitta nusxada ishlashini kafolatlash (localhost port mutex)
    lock_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        lock_sock.bind(("127.0.0.1", 47821))
        lock_sock.listen(1)
    except OSError:
        print("ℹ️ Bot listener allaqachon orqa fonda ishlab turibdi.")
        return

    register_bot_commands(token)
    print("🤖 Interaktiv Telegram Bot tinglash rejimida ishga tushdi...")

    offset = 0
    try:
        init_upds = tg_api_request(token, "getUpdates", {"timeout": 1})
        if init_upds.get("result"):
            offset = init_upds["result"][-1]["update_id"] + 1
    except Exception:
        pass

    # Pomodoro holati: {"mode": None | "work" | "break", "end_ts": 0.0, "minutes": 50}
    pomo: dict = {"mode": None, "end_ts": 0.0, "minutes": 50}

    while True:
        try:
            # 1. Aktiv Pomodoro taymerni tekshirish
            now_ts = time.time()
            if pomo["mode"] == "work" and now_ts >= pomo["end_ts"]:
                mins = pomo["minutes"]
                prog = load_json(PROGRESS_PATH)
                prog["focus_sessions_completed"] = prog.get("focus_sessions_completed", 0) + 1
                prog["total_focus_minutes"] = prog.get("total_focus_minutes", 0) + mins
                save_json(PROGRESS_PATH, prog)

                pomo = {"mode": "break", "end_ts": now_ts + 10 * 60, "minutes": 10}
                send_telegram_message(
                    f"🔔 <b>{mins} DAQIQALIK FOKUS YAKUNLANDI! Barakalla!</b> 🎉\n\n"
                    f"🧠 Jami fokus: <b>{prog['total_focus_minutes'] / 60:.1f} soat</b> ({prog['focus_sessions_completed']}-sessiya)\n"
                    f"☕ Endi <b>10 daqiqa tanaffus</b> boshlandi — ekrandan uzoqlashing, suv iching!\n"
                    f"<i>(10 daqiqadan so'ng sizni yana chaqiraman)</i>"
                )
            elif pomo["mode"] == "break" and now_ts >= pomo["end_ts"]:
                pomo = {"mode": None, "end_ts": 0.0, "minutes": 50}
                send_telegram_message(
                    "🚀 <b>10 daqiqalik tanaffus tugadi!</b>\n\n"
                    "Keyingi raundni boshlaymizmi? Pastdagi <b><code>⏱ Fokus (50 daq)</code></b> tugmasini bosing!"
                )

            poll_timeout = 5 if pomo["mode"] is not None else 25
            res = tg_api_request(token, "getUpdates", {"offset": offset, "timeout": poll_timeout})
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or {}
                chat_id = str((msg.get("chat") or {}).get("id", ""))
                if chat_id != allowed_chat_id:
                    continue

                text = (msg.get("text") or "").strip()
                low = text.lower()

                if low.startswith("/start") or low.startswith("/holat") or "holatim" in low:
                    send_telegram_message(build_holat_html())
                elif low.startswith("/boshlash") or "darsni boshlash" in low:
                    _, _, start_msg = start_lesson_template(open_vscode=True)
                    send_telegram_message(start_msg)
                elif low.startswith("/stop_fokus"):
                    if pomo["mode"] is None:
                        send_telegram_message("ℹ️ Hozir aktiv fokus taymer yo'q.")
                    else:
                        pomo = {"mode": None, "end_ts": 0.0, "minutes": 50}
                        send_telegram_message("🛑 <b>Fokus taymer to'xtatildi.</b>")
                elif low.startswith("/fokus") or "fokus" in low:
                    if pomo["mode"] == "work":
                        rem_sec = max(0, int(pomo["end_ts"] - time.time()))
                        send_telegram_message(
                            f"⏳ <b>Fokus sessiyasi davom etmoqda!</b>\n"
                            f"Yana <b>{rem_sec // 60} daqiqa {rem_sec % 60} soniya</b> qoldi.\n\n"
                            f"<i>To'xtatish uchun: /stop_fokus</i>"
                        )
                    else:
                        # Ixtiyoriy daqiqa: /fokus 25
                        parts = low.split()
                        dur = 50
                        if len(parts) >= 2 and parts[1].isdigit():
                            dur = max(1, min(180, int(parts[1])))
                        end_dt = now_uz() + datetime.timedelta(minutes=dur)
                        pomo = {"mode": "work", "end_ts": time.time() + dur * 60, "minutes": dur}
                        send_telegram_message(
                            f"⏱ <b>{dur} DAQIQALIK FOKUS BOSHLANDI!</b>\n\n"
                            f"🔕 Telefonni ovozsiz qilib chetga qo'ying va faqat kod/matematika ustida ishlang.\n"
                            f"🏁 Tugash vaqti: <b>{end_dt.strftime('%H:%M')}</b>\n\n"
                            f"<i>To'xtatish kerak bo'lsa: /stop_fokus</i>"
                        )
                elif low.startswith("/freeze") or "muzlatish" in low:
                    send_telegram_message(apply_streak_freeze())
                elif low.startswith("/linkedin") or "linkedin" in low:
                    send_telegram_message("🎨 <i>LinkedIn uchun HD rasm va post tayyorlanmoqda (2 soniya)...</i>")
                    cmd_linkedin(source="local", force=True)
                elif low.startswith("/bugun") or "bugungi dars" in low:
                    send_telegram_message(build_bugun_html())
                elif low.startswith("/reja") or "barcha bosqichlar" in low:
                    send_telegram_message(build_reja_html())
                elif low.startswith("/bajarildi") or "topshirish" in low:
                    pull_if_remote()
                    today = today_str()
                    progress = load_json(PROGRESS_PATH)
                    if progress.get("last_completed_date") == today:
                        send_telegram_message("✅ Bugungi dars allaqachon bajarilgan va hisobga olingan! 🔥")
                    else:
                        files = detect_today_work(today)
                        if not files:
                            send_telegram_message(
                                "⚠️ <b>Papkada bugun yozilgan yangi kod topilmadi!</b>\n\n"
                                "1) <b><code>▶️ Darsni boshlash</code></b> tugmasini bosib shablonni VS Code'da oching;\n"
                                "2) Mashqlarni yozib faylni saqlang (<code>Ctrl+S</code>);\n"
                                "3) Keyin qayta <b><code>✅ Topshirish</code></b> bosing."
                            )
                        else:
                            roadmap = load_json(ROADMAP_PATH)
                            done_day, done_msg = mark_today_completed(progress, roadmap, files)
                            save_json(PROGRESS_PATH, progress)
                            send_telegram_message(done_msg)
                            run_git_sync(f"Day {done_day} completed via Telegram")
                else:
                    send_telegram_message(
                        "👇 Pastdagi menyu tugmalaridan birini tanlang:"
                    )
        except KeyboardInterrupt:
            print("🛑 Bot to'xtatildi.")
            break
        except Exception as exc:
            print(f"⚠️ Ulanish kutilmoqda: {exc}")
            time.sleep(5)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI/ML O'quv Rejasi — Discipline Telegram Bot")
    parser.add_argument("--setup", nargs="?", const="", metavar="BOT_TOKEN", help="Telegram botni ulash va Chat ID topish")
    parser.add_argument("--remind", action="store_true", help="Kunlik dars eslatmasini yuborish")
    parser.add_argument("--check", action="store_true", help="Kechki nazorat: kod yozilganini tekshirish va ogohlantirish")
    parser.add_argument("--done", action="store_true", help="Bugungi darsni bajarildi deb belgilash")
    parser.add_argument("--status", action="store_true", help="Hozirgi progress va bugungi darsni ko'rish")
    parser.add_argument("--listen", action="store_true", help="Telegram tugma va buyruqlariga javob berish (fon rejimi)")
    parser.add_argument("--send-holat", action="store_true", help="Hozirgi bosqich va holat xabarini Telegramga yuborish")
    parser.add_argument("--start-lesson", action="store_true", help="Bugungi darslik (HTML) va masalalarni (VS Code) ochish")
    parser.add_argument("--quiz", action="store_true", help="Bugungi mavzudan 5 ta lampochkali testni Telegramga yuborish")
    parser.add_argument("--freeze", action="store_true", help="Bugun uchun Streak Freeze yoqish")
    parser.add_argument("--linkedin", action="store_true", help="LinkedIn uchun post matni va HD rasm yuborish")
    parser.add_argument("--source", choices=["local", "github"], default="local", help="Qayerdan chaqirilayotgani")
    parser.add_argument("--auto-push", action="store_true", help="Bajarilganda avtomatik git commit & push qilish")
    parser.add_argument("--force", action="store_true", help="Bugun yuborilgan bo'lsa ham qayta yuborish")

    args = parser.parse_args()

    if args.setup is not None:
        cmd_setup(args.setup or None)
    elif args.remind:
        cmd_remind(source=args.source, force=args.force)
    elif args.check:
        cmd_check(source=args.source, auto_push=args.auto_push, force=args.force)
    elif args.done:
        cmd_done(auto_push=args.auto_push)
    elif args.start_lesson:
        rel_path, _, msg = start_lesson_template(open_vscode=True, open_browser=True)
        print(f"▶️ Dars tayyor: {rel_path}")
        send_telegram_message(msg)
    elif args.quiz:
        cnt = send_telegram_quiz_polls()
        print(f"🧠 Telegramga {cnt} ta Viktorina savoli yuborildi!")
    elif args.freeze:
        res_msg = apply_streak_freeze()
        print(res_msg)
        send_telegram_message(res_msg)
    elif args.linkedin:
        cmd_linkedin(source=args.source, force=args.force)
    elif args.listen:
        cmd_listen()
    elif args.send_holat:
        load_env()
        token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
        if token:
            register_bot_commands(token)
        send_telegram_message(build_holat_html())
    else:
        refresh_all_views()
        cmd_status()


if __name__ == "__main__":
    main()
