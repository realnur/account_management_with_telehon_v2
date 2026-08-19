import asyncio
import json
import os
import random
import re
import signal
from datetime import datetime

from telethon import TelegramClient
from telethon.errors import FloodWaitError, RPCError, SessionRevokedError, AuthKeyUnregisteredError
from telethon.tl.functions.channels import JoinChannelRequest

ACCOUNTS_FILE = "accounts.json"
PATTERNS_FILE = "subscribe_chats.txt"
SESSIONS_DIR = "sessions"
LOG_DIR = "logs"
LOG_FILE = f"{LOG_DIR}/subscribe.log"

MAX_FLOODWAIT = 600
DELAY_MIN = 3
DELAY_MAX = 6
ACCOUNT_DELAY_MIN = 5
ACCOUNT_DELAY_MAX = 10

os.makedirs(LOG_DIR, exist_ok=True)
STOP_REQUESTED = False

def handle_stop(sig, frame):
    global STOP_REQUESTED
    STOP_REQUESTED = True
    print("\n🛑 Получен сигнал остановки, корректное завершение...")

signal.signal(signal.SIGINT, handle_stop)
signal.signal(signal.SIGTERM, handle_stop)

def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def load_patterns():
    with open(PATTERNS_FILE, encoding="utf-8") as f:
        return [re.compile(l.strip(), re.I) for l in f if l.strip()]


async def process_account(acc):
    if STOP_REQUESTED:
        return

    session = f"{SESSIONS_DIR}/{acc['name']}"
    if not os.path.exists(session + ".session"):
        log(f"⛔ Нет сессии: {acc['name']}")
        return

    client = TelegramClient(session, acc["api_id"], acc["api_hash"])

    try:
        await client.start()
        log(f"🔑 Аккаунт: {acc['name']}")

        with open(f"{PATTERNS_FILE}", encoding="utf-8") as f:
            usernames = [line.strip() for line in f if line.strip()]

        for username in usernames:
            if STOP_REQUESTED:
                break

            try:
                entity = await client.get_entity(username)

                if hasattr(entity, 'megagroup') or hasattr(entity, 'gigagroup') or hasattr(entity, 'broadcast'):
                    await client(JoinChannelRequest(entity))
                    log(f"✅ Подписался: {getattr(entity, 'title', username)}")
                    await asyncio.sleep(random.uniform(DELAY_MIN, DELAY_MAX))
                else:
                    log(f"⏭ {username} - не группа/канал")

            except FloodWaitError as e:
                if e.seconds > MAX_FLOODWAIT:
                    log(f"⏭ FloodWait {e.seconds}s — пропуск")
                    break
                log(f"⏳ FloodWait {e.seconds}s")
                await asyncio.sleep(e.seconds + 5)

            except Exception as e:
                log(f"❌ Ошибка с {username}: {e}")

    except (SessionRevokedError, AuthKeyUnregisteredError):
        log(f"⛔ Сессия отозвана: {acc['name']}")

    finally:
        await client.disconnect()
        log(f"🔌 Завершён: {acc['name']}")

async def main():
    with open(ACCOUNTS_FILE, encoding="utf-8") as f:
        accounts = json.load(f)

    log("🚀 Запуск")

    for acc in accounts:
        if STOP_REQUESTED:
            break
        await process_account(acc)  # ← убрали второй аргумент
        await asyncio.sleep(random.uniform(ACCOUNT_DELAY_MIN, ACCOUNT_DELAY_MAX))

    log("✅ Завершено корректно")

asyncio.run(main())
