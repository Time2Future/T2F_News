import logging
import os
from contextlib import closing, contextmanager

import psycopg2

SCHEMA_NAME = "t2f_news"


@contextmanager
def _connect():
    with closing(psycopg2.connect(get_database_url())) as conn:
        with conn:
            yield conn


def get_database_url():
    provider = os.getenv("DB_PROVIDER", "render").strip().lower()
    if provider == "render":
        url = os.getenv("RENDER_DATABASE_URL") or os.getenv("DATABASE_URL")
        setting = "RENDER_DATABASE_URL или DATABASE_URL"
    elif provider == "supabase":
        url = os.getenv("SUPABASE_DATABASE_URL")
        setting = "SUPABASE_DATABASE_URL"
    else:
        raise ValueError("DB_PROVIDER должен быть render или supabase")
    if not url or not url.strip():
        raise ValueError(f"Не задан адрес базы данных: {setting}")
    return url


def is_news_processed(link):
    with _connect() as conn:
        with conn.cursor() as c:
            c.execute(f"SELECT 1 FROM {SCHEMA_NAME}.processed_news WHERE link = %s", (link,))
            return c.fetchone() is not None


def save_news_entry(title, summary, link, published):
    with _connect() as conn:
        with conn.cursor() as c:
            c.execute(f"""
                INSERT INTO {SCHEMA_NAME}.processed_news (title, summary, link, published, status)
                VALUES (%s, %s, %s, %s, 'pending')
                ON CONFLICT (link) DO UPDATE SET
                    title = EXCLUDED.title,
                    summary = EXCLUDED.summary,
                    published = EXCLUDED.published,
                    status = 'pending'
            """, (title, summary, link, published))
            logging.info(f"💾 Новость сохранена или обновлена: {title}")


def mark_as_sent(link):
    link = link.strip().lower()
    with _connect() as conn:
        with conn.cursor() as c:
            c.execute(f"""
                UPDATE {SCHEMA_NAME}.processed_news
                SET status = 'sent'
                WHERE link = %s
            """, (link,))
            if c.rowcount > 0:
                logging.info(f"✅ Статус обновлён на 'sent': {link}")
            else:
                logging.warning(f"⚠️ Не удалось обновить: ссылка не найдена — {link}")


def get_pending_news():
    with _connect() as conn:
        with conn.cursor() as c:
            c.execute(f"""
                SELECT title, summary, link, published
                FROM {SCHEMA_NAME}.processed_news
                WHERE status = 'pending'
                ORDER BY published ASC
            """)
            news = c.fetchall()
            logging.info(f"Получено {len(news)} новостей со статусом 'pending'")
            return news


def is_already_sent(link):
    with _connect() as conn:
        with conn.cursor() as c:
            c.execute(f"SELECT status FROM {SCHEMA_NAME}.processed_news WHERE link = %s", (link,))
            row = c.fetchone()
            result = row is not None and row[0] == 'sent'
            logging.info(f"Проверка, отправлена ли новость ({link}): {result}")
            return result


def mark_as_ignored(link):
    link = link.strip().lower()
    with _connect() as conn:
        with conn.cursor() as c:
            c.execute(f"""
                UPDATE {SCHEMA_NAME}.processed_news
                SET status = 'ignored'
                WHERE link = %s
            """, (link,))
            if c.rowcount > 0:
                logging.info(f"🚫 Статус обновлён на 'ignored': {link}")
            else:
                logging.warning(f"❗️Не удалось обновить: ссылка не найдена — {link}")
