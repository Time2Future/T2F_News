import asyncio
import logging
import math
import os

from dotenv import load_dotenv
from openai import OpenAI

from database import get_pending_news, is_already_sent, mark_as_ignored, mark_as_sent
from news_tools import fetch_ai_news
from telegram_bot import send_message_to_channel, send_message_to_slovenian_channel
from telegram_format import escape_telegram_text, format_telegram_link

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

ENABLE_SLOVENIAN = os.getenv("ENABLE_SLOVENIAN", "false").lower() == "true"

IGNORE_KEYWORDS = [
    "Prime Day",
    "Best Buy",
    "Walmart",
    "Disrupt",
    "Black Friday",
    "Cyber Monday",
    "holiday deals",
    "sales event",
]


def should_ignore(news_item):
    title = (news_item.get("title") or "").lower()
    summary = (news_item.get("summary") or "").lower()
    text = f"{title} {summary}"
    return any(keyword.lower() in text for keyword in IGNORE_KEYWORDS)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
client = OpenAI(api_key=OPENAI_API_KEY)


def generate_telegram_post(news_item):
    logging.info(f"Генерация поста для: {news_item['title']}")
    prompt = (
        f"Сделай короткий и простой пост только с фактами для Telegram на основе "
        f"следующей новости:\n\n"
        f"Заголовок: {news_item['title']}\n"
        f"Описание: {news_item['summary']}\n"
        f"Ссылка: {news_item['link']}\n\n"
        f"Требования:\n"
        f"- Язык: русский\n"
        f"- Стиль: простой и понятный\n"
        f"- Длина: до 500 символов\n"
        f"- Включи 1–3 эмодзи перед текстом новости (не в конце)"
        f"- Начинай текст новости с первой строки, сразу после эмодзи"
        f"- Не используй квадратные скобки и Markdown"
        f"- Не делай оценку события в новости"
        f"- Не добавляй эмоционально окрашенного финального предложения в конце новости"
        f"- Не давай ссылку на источник в посте"
    )

    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=300
    )

    post_body = escape_telegram_text(response.choices[0].message.content.strip())
    return (
        f"{post_body}\n\n"
        f"{format_telegram_link(news_item['link'], 'Подробнее')}\n\n"
        f"☝️ <a href=\"https://t.me/t2fAInews\">T2F News</a> | "
        f"✍️ <a href=\"https://t.me/t2fmedia\">Канал про AI</a>"
    )


def generate_telegram_post_slovenian(news_item):
    logging.info(f"Генерация словенского поста для: {news_item['title']}")
    prompt = (
        f"Napiši kratek in preprost objavo samo s fakti za Telegram na podlagi "
        f"naslednje novice:\n\n"
        f"Naslov: {news_item['title']}\n"
        f"Opis: {news_item['summary']}\n"
        f"Povezava: {news_item['link']}\n\n"
        f"Zahteve:\n"
        f"- Jezik: slovenski (Slovenščina)\n"
        f"- Stil: preprost in razumljiv\n"
        f"- Dolžina: do 500 znakov\n"
        f"- Vključi 1–3 emodžije pred besedilom novice (ne na koncu)\n"
        f"- Začni besedilo takoj po emodžijih v prvi vrstici\n"
        f"- Ne uporabljaj oglatih oklepajev in Markdown-a\n"
        f"- Ne ocenjuj dogodka v novici\n"
        f"- Ne dodajaj čustveno obarvanega zaključnega stavka\n"
        f"- Ne dajaj povezave na vir v objavi\n"
    )
    response = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=300
    )
    post_body = escape_telegram_text(response.choices[0].message.content.strip())
    return (
        f"{post_body}\n\n"
        f"{format_telegram_link(news_item['link'], 'Več')}\n\n"
        f"☝️ <a href=\"https://t.me/t2fAInewsSI\">T2F News Slovenija</a>"
    )


async def publish_with_delay(news_item, delay_minutes):
    logging.info(f"Старт publish_with_delay: {news_item}, задержка: {delay_minutes} мин")
    await asyncio.sleep(delay_minutes * 60)
    if should_ignore({
        "title": news_item[0],
        "summary": news_item[1],
        "link": news_item[2]
    }):
        logging.info(f"Новость проигнорирована по ключевым словам: {news_item[2]}")
        return
    try:
        if is_already_sent(news_item[2]):
            logging.info(f"Уже отправлено, пропускаем: {news_item[2]}")
            return
        post = generate_telegram_post({
            "title": news_item[0],
            "summary": news_item[1],
            "link": news_item[2]
        })
        logging.info(f"Отправка новости: {news_item[2]}")
        await send_message_to_channel(post)
        if ENABLE_SLOVENIAN:
            try:
                sl_post = generate_telegram_post_slovenian({
                    "title": news_item[0],
                    "summary": news_item[1],
                    "link": news_item[2]
                })
                await send_message_to_slovenian_channel(sl_post)
            except Exception as e2:
                logging.error(f"Ошибка генерации/отправки словенской версии: {e2}")
        mark_as_sent(news_item[2])
        logging.info(f"Новость успешно отправлена: {news_item[2]}")
    except Exception as e:
        logging.error(f"Ошибка при отложенной публикации: {e}")

async def async_main():
    logging.info("Старт async_main")
    fetch_ai_news()
    pending = get_pending_news()
    logging.info(f"Получено новостей: {len(pending) if pending else 0}")

    if not pending:
        logging.info("Нет новых новостей.")
        return

    first = pending[0]
    if should_ignore({
        "title": first[0],
        "summary": first[1],
        "link": first[2]
    }):
        logging.info(f"Первая новость проигнорирована по ключевым словам: {first[2]}")
        mark_as_ignored(first[2])
    else:
        try:
            logging.info(f"Генерация и отправка первой новости: {first[2]}")
            post = generate_telegram_post({
                "title": first[0],
                "summary": first[1],
                "link": first[2]
            })
            await send_message_to_channel(post)
            if ENABLE_SLOVENIAN:
                try:
                    sl_post = generate_telegram_post_slovenian({
                        "title": first[0],
                        "summary": first[1],
                        "link": first[2]
                    })
                    await send_message_to_slovenian_channel(sl_post)
                except Exception as e2:
                    logging.error(f"Ошибка генерации/отправки словенской версии: {e2}")
            mark_as_sent(first[2])
            logging.info(f"Первая новость успешно отправлена: {first[2]}")
        except Exception as e:
            logging.error(f"Ошибка при отправке первой новости: {e}")

    rest = pending[1:]
    if rest:
        cron_interval = 10  # Cron запускается каждые 10 минут
        active_window = cron_interval - 1  # 9 минут на публикации
        interval = max(1, math.floor(active_window / len(rest)))
        logging.info(f"Планирую {len(rest)} отложенных публикаций, интервал: {interval} мин")
        tasks = []
        for i, item in enumerate(rest):
            if should_ignore({
                "title": item[0],
                "summary": item[1],
                "link": item[2]
            }):
                logging.info(f"Новость проигнорирована по ключевым словам: {item[2]}")
                mark_as_ignored(item[2])
                continue
            delay = (i + 1) * interval
            tasks.append(publish_with_delay(item, delay))
        await asyncio.gather(*tasks, return_exceptions=True)

    logging.info("🎉 Скрипт завершил работу.")

def main():
    asyncio.run(async_main())

if __name__ == "__main__":
    main()
