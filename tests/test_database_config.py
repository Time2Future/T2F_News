import os
import unittest
from unittest.mock import patch

from database import get_database_url


class DatabaseConfigTests(unittest.TestCase):
    def test_default_preserves_database_url(self):
        with patch.dict(os.environ, {"DATABASE_URL": "render-url"}, clear=True):
            self.assertEqual(get_database_url(), "render-url")

    def test_render_explicit_url_takes_precedence(self):
        with patch.dict(
            os.environ,
            {"DB_PROVIDER": "render", "DATABASE_URL": "old", "RENDER_DATABASE_URL": "render-url"},
            clear=True,
        ):
            self.assertEqual(get_database_url(), "render-url")

    def test_supabase_never_falls_back_to_render(self):
        with patch.dict(
            os.environ,
            {"DB_PROVIDER": "supabase", "DATABASE_URL": "render-url"},
            clear=True,
        ):
            with self.assertRaises(ValueError):
                get_database_url()

    def test_supabase_url(self):
        with patch.dict(
            os.environ,
            {"DB_PROVIDER": "supabase", "SUPABASE_DATABASE_URL": "supabase-url"},
            clear=True,
        ):
            self.assertEqual(get_database_url(), "supabase-url")

    def test_invalid_provider_and_empty_url_fail(self):
        for env in ({"DB_PROVIDER": "invalid"}, {"DATABASE_URL": "  "}):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                with self.assertRaises(ValueError):
                    get_database_url()


if __name__ == "__main__":
    unittest.main()