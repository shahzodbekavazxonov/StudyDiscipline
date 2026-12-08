#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Discipline & Accountability Telegram Bot (Lokal + GitHub Actions 24/7)
Hech qanday tashqi pip kutubxona talab qilmaydi (Python 3.10+ standart kutubxonasi).
"""

import argparse
import datetime
import html
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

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
IGNORED_FILES = {".env", ".gitignore", "README.md", "topshirish.bat"}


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


def send_telegram_message(text: str) -> bool:
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("⚠️ TELEGRAM_BOT_TOKEN yoki TELEGRAM_CHAT_ID topilmadi (.env faylni tekshiring).")
        print("--- Yuborilishi kerak bo'lgan xabar ---")
        print(text)
        print("---------------------------------------")
        return False

    res = tg_api_request(
        token,
        "sendMessage",
        {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
    )
    if res.get("ok"):
        print("✅ Telegram xabar muvaffaqiyatli yuborildi!")
        return True
    print(f"⚠️ Telegram javobi: {res}")
    return False


def detect_today_work(target_date: str) -> list[str]:
    """
    Bugungi sanada (Asia/Tashkent bo'yicha) yaratilgan yoki o'zgartirilgan
    dars fayllarini ham lokal papkadan, ham git tarixidan qidiradi.
    """
    found: set[str] = set()

    # 1. Lokal fayl tizimi bo'yicha tekshirish (mtime Asia/Tashkent bo'yicha)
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
                        found.add(rel)
        except OSError:
            pass

    return sorted(found)


def pull_if_remote() -> None:
    """GitHub Actions bilan sinxron bo'lishi uchun remote'dan oxirgi holatni tortib oladi."""
    if not (ROOT_DIR / ".git").exists():
        return
    try:
        remote_proc = subprocess.run(["git", "remote"], cwd=ROOT_DIR, capture_output=True, text=True, check=False)
        if remote_proc.stdout.strip():
            subprocess.run(
                ["git", "pull", "--rebase", "--autostash"],
                cwd=ROOT_DIR,
                capture_output=True,
                text=True,
                timeout=25,
                check=False,
            )
    except (OSError, subprocess.TimeoutExpired):
        pass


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

        subprocess.run(["git", "commit", "-m", commit_message], cwd=ROOT_DIR, check=False)
        remote_proc = subprocess.run(["git", "remote"], cwd=ROOT_DIR, capture_output=True, text=True, check=False)
        if remote_proc.stdout.strip():
            pull_if_remote()
            push_proc = subprocess.run(["git", "push"], cwd=ROOT_DIR, check=False)
            return push_proc.returncode == 0
        return True
    except OSError:
        return False


def mark_today_completed(progress: dict, roadmap: dict, files: list[str]) -> tuple[int, str]:
    """Bugungi darsni bajarildi deb belgilaydi va hisobot matnini qaytaradi."""
    today = today_str()
    current_day = progress.get("current_day", 1)
    last_done = progress.get("last_completed_date", "")

    if last_done == today:
        done_day = max(1, current_day - 1)
    else:
        done_day = current_day
        # Kecha bajarilganmi tekshiramiz (streak davomiyligi uchun)
        yesterday = (now_uz().date() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        if last_done == yesterday:
            progress["streak"] = progress.get("streak", 0) + 1
        else:
            progress["streak"] = 1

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

    msg = (
        f"✅ <b>BARAKALLA! {done_day}-kun vazifasi bajarildi!</b>\n\n"
        f"📌 <b>Bosqich:</b> {html.escape(lesson['stage'])}\n"
        f"📂 <b>Bugungi kod:</b> {files_str}\n"
        f"🔥 <b>Streak:</b> {progress['streak']} kun uzluksiz (Rekord: {progress['longest_streak']} kun)\n"
        f"📊 <b>Umumiy progress:</b>\n<code>{bar}</code>\n\n"
        f"🚀 Ertaga <b>{progress['current_day']}-kun</b> mavzusiga o'tamiz. Yaxshi dam oling!"
    )
    return done_day, msg


def cmd_remind(source: str, force: bool) -> None:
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
    if source == "local":
        pull_if_remote()
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    today = today_str()

    if progress.get("last_completed_date") == today and not force:
        print(f"✅ Bugun ({today}) dars allaqachon tasdiqlangan!")
        return

    files = detect_today_work(today)
    if files:
        done_day, msg = mark_today_completed(progress, roadmap, files)
        save_json(PROGRESS_PATH, progress)
        send_telegram_message(msg)
        if auto_push:
            pushed = run_git_sync(f"Day {done_day} completed: {', '.join(files)}")
            if pushed:
                print("☁️ O'zgarishlar GitHub'ga avtomatik yuklandi!")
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


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="AI/ML O'quv Rejasi — Discipline Telegram Bot")
    parser.add_argument("--setup", nargs="?", const="", metavar="BOT_TOKEN", help="Telegram botni ulash va Chat ID topish")
    parser.add_argument("--remind", action="store_true", help="Kunlik dars eslatmasini yuborish")
    parser.add_argument("--check", action="store_true", help="Kechki nazorat: kod yozilganini tekshirish va ogohlantirish")
    parser.add_argument("--done", action="store_true", help="Bugungi darsni bajarildi deb belgilash")
    parser.add_argument("--status", action="store_true", help="Hozirgi progress va bugungi darsni ko'rish")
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
    else:
        cmd_status()


if __name__ == "__main__":
    main()
