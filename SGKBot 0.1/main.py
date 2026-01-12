import asyncio

from aiogram import Bot, Dispatcher,types
from Config import TOKEN
from aiogram.filters import Command, CommandStart
import reminder_woker

from app.handlers import router
import app.Database
import time


BOT_TOKEN = (TOKEN) # Токен бота

bot = Bot(token = BOT_TOKEN) # Создание бота
dispatcher = Dispatcher() # Создание Диспетчера

# Главная функция запуска бота
async def main():
    dispatcher.include_router(router) # Передаём диспетчеру роутер чтобы работать с ним вне этого файла
    asyncio.create_task(reminder_woker.start_reminder(bot))
    await dispatcher.start_polling(bot) # Бот начинает принимать сообщения от пользователя в Тг

# Проверка чтобы функция могла запустится только из этого файла
if __name__ == "__main__":
    while True:
        try:
            asyncio.run(main()) # Запускаю главную функцию

        except KeyboardInterrupt:
            print("Бот остановлен")
        except :
            time.sleep(5)