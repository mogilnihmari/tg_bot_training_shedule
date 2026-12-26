import os
import sys
import time
from datetime import date, datetime
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

if not TELEGRAM_TOKEN or not CHAT_ID:
    raise ValueError("Не знайдено TELEGRAM_TOKEN або CHAT_ID у змінних оточення!")

CHAT_ID = int(CHAT_ID)
URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN.strip()}/sendPoll"

MAX_ATTEMPTS = 3      # скільки разів пробувати відправити одне опитування
RETRY_WAIT = 5        # пауза перед повторною спробою, секунд
PAUSE_BETWEEN = 2     # пауза між опитуваннями, секунд

# Періоди, коли опитування НЕ відправляються (обидві дати включно)
SKIP_PERIODS = [
    (date(2026, 12, 26), date(2027, 1, 1)),  # новорічні свята
]

POLLS = [
    {"question": "❓Хто буде присутнім на тренуванні на 9:00?", "options": ["✅Так", "❌Ні"]},
    {"question": "❓Хто буде присутнім на тренуванні на 10:00?", "options": ["✅Так", "❌Ні"]},
    {"question": "❓Хто буде присутнім на тренуванні на 19:45?", "options": ["✅Так", "❌Ні"]},
]


def is_paused(today):
    return any(start <= today <= end for start, end in SKIP_PERIODS)


def send_poll(poll_data):
    """Відправляє одне опитування з повторними спробами. Повертає True, якщо успішно."""
    payload = {
        "chat_id": CHAT_ID,
        "question": poll_data["question"],
        "options": poll_data["options"],
        "is_anonymous": False,
    }

    for attempt in range(1, MAX_ATTEMPTS + 1):
        wait = RETRY_WAIT
        try:
            response = requests.post(URL, json=payload, timeout=20)
            result = response.json()

            if result.get("ok"):
                print(f"✅ Відправлено: {poll_data['question']}")
                return True

            print(f"❌ Спроба {attempt}: помилка Telegram: {result}")
            retry_after = result.get("parameters", {}).get("retry_after")
            if retry_after:
                wait = retry_after + 1
        except Exception as e:
            print(f"❌ Спроба {attempt}: помилка запиту: {e}")

        if attempt < MAX_ATTEMPTS:
            print(f"   Чекаю {wait} с і пробую ще раз...")
            time.sleep(wait)

    return False


def send_all_polls():
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Запуск відправки опитувань...")

    failed = []
    for poll_data in POLLS:
        if not send_poll(poll_data):
            failed.append(poll_data["question"])
        time.sleep(PAUSE_BETWEEN)

    if failed:
        print("⛔ Не вдалося відправити:")
        for q in failed:
            print(f"   - {q}")
        sys.exit(1)  # запуск у GitHub стане червоним

    print("🎉 Усі опитування відправлено")


today = datetime.now(ZoneInfo("Europe/Kiev")).date()  # дата за Києвом
if is_paused(today):
    print(f"⏸ {today}: пауза, опитування не відправляються")
    sys.exit(0)

send_all_polls()
