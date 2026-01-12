import asyncio
import sqlite3 as sq
from datetime import datetime
from aiogram import Bot
from Config import TOKEN

DB_PATH = "BotUsers.db"
TOKEN = TOKEN

bot = Bot(TOKEN)

CHECK_INTERVAL = 300  # 5 минут
THRESHOLDS = [9999]   # пока только одно напоминание


async def check_deadlines():
    while True:
        now = datetime.now()

        # ✅ 1. Загружаем дедлайны
        with sq.connect(DB_PATH) as con:
            cur = con.cursor()
            cur.execute("SELECT id, user_id, name, deadline, notified FROM Deadlines")
            rows = cur.fetchall()

        # ✅ 2. Удаляем просроченные
        for task_id, user_id, name, deadline_str, notified in rows:
            deadline = datetime.strptime(deadline_str, "%Y-%m-%d %H:%M:%S")

            if deadline < now:
                with sq.connect(DB_PATH) as con:
                    con.execute("DELETE FROM Deadlines WHERE id = ?", (task_id,))
                continue

        # ✅ 3. Снова загружаем дедлайны (после удаления)
        with sq.connect(DB_PATH) as con:
            cur = con.cursor()
            cur.execute("SELECT id, user_id, name, deadline, notified FROM Deadlines")
            rows = cur.fetchall()

        # ✅ 4. Отправляем уведомления
        for task_id, user_id, name, deadline_str, notified in rows:
            deadline = datetime.strptime(deadline_str, "%Y-%m-%d %H:%M:%S")
            delta_days = (deadline - now).days

            if delta_days < 0:
                continue

            notified_list = notified.split(",") if notified else []

            for threshold in THRESHOLDS:
                if delta_days <= threshold and str(threshold) not in notified_list:

                    await bot.send_message(
                        user_id,
                        f"Напоминание!\n\n"
                        f"До сдачи задания <b>{name}</b> осталось {delta_days} дней."
                    )

                    notified_list.append(str(threshold))

                    with sq.connect(DB_PATH) as con:
                        con.execute("""
                            UPDATE Deadlines
                            SET notified = ?
                            WHERE id = ?
                        """, (",".join(notified_list), task_id))

        await asyncio.sleep(CHECK_INTERVAL)


async def start_reminder(bot_instance):
    global bot
    bot = bot_instance
    await check_deadlines()
