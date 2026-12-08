import os
from telegram import Bot

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID")
SL_TELEGRAM_BOT_TOKEN = os.getenv("SL_TELEGRAM_BOT_TOKEN")
SL_CHANNEL_ID = os.getenv("SL_CHANNEL_ID")

bot_ru = Bot(token=TELEGRAM_TOKEN)
bot_sl = Bot(token=SL_TELEGRAM_BOT_TOKEN) if SL_TELEGRAM_BOT_TOKEN else None


async def send_message_to_channel(message: str):
    await bot_ru.send_message(chat_id=TELEGRAM_CHANNEL_ID, text=message, parse_mode='HTML')


async def send_message_to_slovenian_channel(message: str):
    if not bot_sl or not SL_CHANNEL_ID:
        return
    await bot_sl.send_message(chat_id=SL_CHANNEL_ID, text=message, parse_mode='HTML')