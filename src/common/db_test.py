import pathlib
import tempfile
import unittest

from common import db


class TestDbGeneral(unittest.TestCase):
    def test_connect_and_apply_migrations(self):
        def get_migrations() -> list[str]:
            return [row["name"] for row in db.sql_query("SELECT name FROM migrations ORDER BY name")]

        with tempfile.TemporaryDirectory() as tmp_dir:
            test_db_path = pathlib.Path(tmp_dir) / "test.db"

            db.connect(test_db_path)
            try:
                applied_migrations = get_migrations()
            finally:
                db.disconnect()

            migrations_dir = pathlib.Path(__file__).parent.parent / "migrations"
            expected_migrations = sorted(path.name for path in migrations_dir.glob("*.txt"))
            self.assertEqual(applied_migrations, expected_migrations)

            # Reconnecting should not apply any migration twice.
            db.connect(test_db_path)
            try:
                reapplied_migrations = get_migrations()
            finally:
                db.disconnect()

            self.assertEqual(reapplied_migrations, expected_migrations)
