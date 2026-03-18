import asyncio
import logging

import os
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher

from handlers.user import router as user_router
from handlers.payment import router as pay_router
from handlers.tarif import router as tarif_router

from database.db import Database

logging.basicConfig(level=logging.INFO)

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
bot = Bot(token=BOT_TOKEN, parse_mod="HTML")
dp = Dispatcher()

db = Database('database/vpn_bot.db')

class DbMiddleware:
    def __init__(self, db):
        self.db = db
    
    async def __call__(self, handler, event, data):
        data['db'] = self.db  # Теперь db доступен во всех хендлерах
        data['run_sync'] = asyncio.to_thread
        return await handler(event, data)

dp.update.middleware(DbMiddleware(db))

async def main():
    
    dp.include_routers(user_router, pay_router, tarif_router)

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
