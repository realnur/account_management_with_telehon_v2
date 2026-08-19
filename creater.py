import json
import os
import sys
from telethon import TelegramClient
from telethon.errors import ApiIdInvalidError, PhoneNumberInvalidError

ACCOUNTS_FILE = "accounts.json"
SESSIONS_DIR = "sessions"

os.makedirs(SESSIONS_DIR, exist_ok=True)

# загрузка существующих аккаунтов
if os.path.exists(ACCOUNTS_FILE):
    with open(ACCOUNTS_FILE, encoding="utf-8") as f:
        accounts = json.load(f)
else:
    accounts = []


def save_accounts():
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(accounts, f, indent=2, ensure_ascii=False)


while True:
    try:
        print("\n=== СОЗДАНИЕ НОВОЙ СЕССИИ ===")

        name = input("Имя аккаунта (acc1 / Enter для выхода): ").strip()
        if not name:
            print("Выход.")
            break

        # защита от дубликатов
        if any(a["name"] == name for a in accounts):
            print("❌ Аккаунт с таким именем уже есть")
            continue

        phone = input("Телефон (+7...): ").strip()
        api_id = int(input("API ID: ").strip())
        api_hash = input("API HASH: ").strip()

        session_file = f"{SESSIONS_DIR}/{name}.session"
        if os.path.exists(session_file):
            print("❌ Сессия с таким именем уже существует")
            continue

        client = TelegramClient(
            f"{SESSIONS_DIR}/{name}",
            api_id,
            api_hash
        )

        print("⏳ Отправка кода...")
        client.start(phone=phone)

        # если дошли сюда — API корректные
        accounts.append({
            "name": name,
            "phone": phone,
            "api_id": api_id,
            "api_hash": api_hash
        })
        save_accounts()

        print(f"✅ Сессия создана и сохранена: {name}")

        client.disconnect()

    except KeyboardInterrupt:
        print("\n⛔ Отмена пользователем. Всё сохранено корректно.")
        break

    except ApiIdInvalidError:
        print("❌ НЕВЕРНЫЙ API ID / API HASH")
        if os.path.exists(session_file):
            os.remove(session_file)

    except PhoneNumberInvalidError:
        print("❌ Неверный формат номера телефона")
        if os.path.exists(session_file):
            os.remove(session_file)

    except Exception as e:
        print(f"❌ Ошибка: {e}")
        if 'session_file' in locals() and os.path.exists(session_file):
            os.remove(session_file)

    finally:
        try:
            client.disconnect()
        except Exception:
            pass
