from html import escape
from urllib.parse import urlsplit


def escape_telegram_text(text: str) -> str:
    return escape(text, quote=False)


def format_telegram_link(url: str, label: str) -> str:
    if (
        not isinstance(url, str)
        or url != url.strip()
        or any(ord(character) < 32 or ord(character) == 127 for character in url)
    ):
        raise ValueError("Source link must be a valid HTTP or HTTPS URL")

    try:
        parsed_url = urlsplit(url)
    except ValueError as error:
        raise ValueError("Source link must be a valid HTTP or HTTPS URL") from error

    if (
        parsed_url.scheme not in {"http", "https"}
        or not parsed_url.hostname
        or parsed_url.username
        or parsed_url.password
    ):
        raise ValueError("Source link must be a valid HTTP or HTTPS URL")

    return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'