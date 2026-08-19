import asyncio
import json
import os
from telethon import TelegramClient
from telethon.tl.functions.messages import GetDialogFiltersRequest

ACCOUNTS_FILE = "accounts.json"
SESSIONS_DIR = "sessions"

def load_account(name):
    with open(ACCOUNTS_FILE, encoding="utf-8") as f:
        for acc in json.load(f):
            if acc["name"] == name:
                return acc
    return None

async def main():
    session_name = input("Имя сессии: ").strip()
    folder_name = input("Название папки: ").strip()

    acc = load_account(session_name)
    if not acc:
        print("❌ Аккаунт не найден")
        return

    client = TelegramClient(
        os.path.join(SESSIONS_DIR, session_name),
        acc["api_id"],
        acc["api_hash"]
    )

    await client.start()

    result = await client(GetDialogFiltersRequest())
    target_folder = None

    for f in result.filters:
        if hasattr(f, "title") and f.title and f.title.text == folder_name:
            target_folder = f
            break

    if not target_folder:
        print("❌ Папка не найдена")
        await client.disconnect()
        return

    peers = []
    if target_folder.include_peers:
        peers.extend(target_folder.include_peers)
    if target_folder.pinned_peers:
        peers.extend(target_folder.pinned_peers)

    if not peers:
        print("⚠️ В папке нет явно добавленных чатов")
        await client.disconnect()
        return

    output_file = f"folder_{folder_name}_{session_name}.txt"
    count = 0

    with open(output_file, "w", encoding="utf-8") as f:
        for peer in peers:
            try:
                entity = await client.get_entity(peer)
                username = getattr(entity, "username", None)
                if username:
                    f.write("@" + username + "\n")
                else:
                    title = getattr(entity, "title", None) or getattr(entity, "first_name", None)
                    if title:
                        f.write(title + "\n")
            except Exception as e:
                print("⚠️ Ошибка получения чата:", e)

    await client.disconnect()

    print(f"\n📄 Файл создан: {output_file}")
    print(f"📊 Найдено элементов: {count}")

asyncio.run(main())
