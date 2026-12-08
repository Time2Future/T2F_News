import unittest

from telegram_format import escape_telegram_text, format_telegram_link


class TelegramFormatTests(unittest.TestCase):
    def test_escapes_model_output_as_text(self):
        self.assertEqual(
            escape_telegram_text('<img src=x onerror="alert(1)">'),
            '&lt;img src=x onerror="alert(1)"&gt;',
        )

    def test_escapes_url_attribute_and_label(self):
        result = format_telegram_link(
            'https://example.com/?q="x"&other=1',
            "<Подробнее>",
        )

        self.assertEqual(
            result,
            '<a href="https://example.com/?q=&quot;x&quot;&amp;other=1">&lt;Подробнее&gt;</a>',
        )

    def test_rejects_non_http_links_and_embedded_credentials(self):
        for url in (
            "javascript:alert(1)",
            "https:///missing-host",
            "https://user:password@example.com/news",
            None,
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                format_telegram_link(url, "Read more")

    def test_rejects_whitespace_and_control_characters(self):
        for url in (" https://example.com/news", "https://example.com/\nnews"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                format_telegram_link(url, "Read more")


if __name__ == "__main__":
    unittest.main()