import os
import unittest
from unittest.mock import patch

from database import get_database_url


class DatabaseConfigTests(unittest.TestCase):
    def test_supabase_url(self):
        with patch.dict(
            os.environ,
            {"SUPABASE_DATABASE_URL": "supabase-url"},
            clear=True,
        ):
            self.assertEqual(get_database_url(), "supabase-url")

    def test_legacy_database_urls_are_not_used(self):
        for env in (
            {"DATABASE_URL": "legacy-url"},
            {"SUPABASE_DATABASE_URL": "  "},
        ):
            with self.subTest(env=env), patch.dict(os.environ, env, clear=True):
                with self.assertRaises(ValueError):
                    get_database_url()


if __name__ == "__main__":
    unittest.main()