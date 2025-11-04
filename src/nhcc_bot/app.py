from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand
from .config.settings import settings
from .handlers import router
from .utils.logging import setup_logging


async def set_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="/start", description="Start the bot"),
        BotCommand(command="/calendar", description="Show upcoming lessons"),
        BotCommand(command="/book", description="Book a new lesson"),
    ]
    await bot.set_my_commands(commands)


async def main() -> None:
    setup_logging()
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)

    await set_commands(bot)
    await dp.start_polling(bot)


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

