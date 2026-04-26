# ==========================================
# bot.py — точка входа
# ==========================================

import asyncio
import logging
import sys
import winreg
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession

from config import BOT_TOKEN
from database.db import init_db
from handlers import user, admin
from scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)


def get_system_proxy():
    """Читает системный прокси из реестра Windows."""
    try:
        reg = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
        )
        proxy_enable, _ = winreg.QueryValueEx(reg, "ProxyEnable")
        if proxy_enable:
            proxy_server, _ = winreg.QueryValueEx(reg, "ProxyServer")
            if proxy_server:
                logger.info(f"Системный прокси: {proxy_server}")
                return proxy_server
    except Exception as e:
        logger.info(f"Прокси не найден: {e}")
    return None


async def main():
    logger.info("Инициализация БД...")
    init_db()

    # Пытаемся взять системный прокси
    proxy = get_system_proxy()

    if proxy:
        if not proxy.startswith("http"):
            proxy = f"http://{proxy}"
        logger.info(f"Подключение через прокси: {proxy}")
        session = AiohttpSession(proxy=proxy)
        bot = Bot(
            token=BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
            session=session,
        )
    else:
        logger.info("Подключение напрямую")
        bot = Bot(
            token=BOT_TOKEN,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )

    dp = Dispatcher()
    dp.include_router(user.router)
    dp.include_router(admin.router)

    logger.info("Запуск планировщика...")
    start_scheduler()

    logger.info("Бот запущен!")

    try:
        await dp.start_polling(bot, skip_updates=True)
    finally:
        logger.info("Бот остановлен.")
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
