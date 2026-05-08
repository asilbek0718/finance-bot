import asyncio
import logging
from aiogram import Bot, Dispatcher

from bot.config import BOT_TOKEN
from bot.database.db import init_db
from bot.handlers import basic, manual, reports, voice, balance

async def main():
    # Setup logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize DB
    await init_db()
    
    # Initialize Bot and Dispatcher
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    
    # Include routers
    dp.include_router(basic.router)
    dp.include_router(manual.router)
    dp.include_router(reports.router)
    dp.include_router(voice.router)
    dp.include_router(balance.router)
    
    # Start polling
    if BOT_TOKEN == "dummy_token_to_prevent_import_crash":
        logging.error("Cannot start bot with missing BOT_TOKEN.")
        print("Bot could not start because BOT_TOKEN is missing. Please check your .env file.")
        return
        
    logging.info("Starting bot...")
    print("Bot started")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped!")
