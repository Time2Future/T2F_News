from contextlib import closing

import psycopg2

from database import SCHEMA_NAME, get_database_url


def main():
    with closing(psycopg2.connect(get_database_url())) as conn:
        with conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    f"SELECT title, published, link, status "
                    f"FROM {SCHEMA_NAME}.processed_news "
                    "ORDER BY published DESC LIMIT %s",
                    (10,),
                )
                rows = cursor.fetchall()

    for row in rows:
        print("📌", row[0])
        print("🕒", row[1])
        print("🔗", row[2])
        print("📤 Статус:", row[3])
        print("-" * 50)


if __name__ == "__main__":
    main()