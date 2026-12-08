import os
import unittest
from unittest.mock import AsyncMock, patch

with patch.dict(
    os.environ,
    {
        "OPENAI_API_KEY": "test-key",
        "TELEGRAM_TOKEN": "123456:ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghi",
    },
):
    import main


class MainTests(unittest.IsolatedAsyncioTestCase):
    async def test_publishes_only_first_pending_news_per_run(self):
        pending = [
            ("First news", "First summary", "https://example.com/first", None),
            ("Second news", "Second summary", "https://example.com/second", None),
        ]

        with (
            patch.object(main, "fetch_ai_news"),
            patch.object(main, "get_pending_news", return_value=pending),
            patch.object(main, "should_ignore", return_value=False),
            patch.object(main, "ENABLE_SLOVENIAN", False),
            patch.object(main, "generate_telegram_post", return_value="First post") as generate,
            patch.object(main, "send_message_to_channel", new_callable=AsyncMock) as send,
            patch.object(main, "mark_as_sent") as mark_as_sent,
            patch("main.asyncio.sleep", new_callable=AsyncMock) as sleep,
        ):
            await main.async_main()

        generate.assert_called_once_with(
            {
                "title": "First news",
                "summary": "First summary",
                "link": "https://example.com/first",
            }
        )
        send.assert_awaited_once_with("First post")
        mark_as_sent.assert_called_once_with("https://example.com/first")
        sleep.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()