import sqlite3
import sys
import tarfile
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]))
import backup


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.data = self.root / "data"
        (self.data / "вложенная").mkdir(parents=True)
        (self.data / "a.txt").write_text("привет", encoding="utf-8")
        (self.data / "вложенная" / "b.bin").write_bytes(bytes(range(256)) * 500)
        (self.data / "__pycache__").mkdir()
        (self.data / "__pycache__" / "x.pyc").write_text("мусор")
        self.job = backup.Job("bot", [self.data], self.root / "out")


class Archive(Base):
    def test_round_trip(self):
        path, count, _ = backup.create(self.job)
        self.assertEqual(count, 2)
        backup.restore(path, self.root / "back")
        self.assertEqual((self.root / "back/data/a.txt").read_text(encoding="utf-8"), "привет")
        self.assertEqual((self.root / "back/data/вложенная/b.bin").read_bytes(), (self.data / "вложенная/b.bin").read_bytes())

    def test_target_inside_source_is_skipped(self):
        self.job.target = self.data / "copies"
        backup.create(self.job, datetime(2027, 1, 1))
        self.assertEqual(backup.create(self.job, datetime(2027, 1, 2))[1], 2)

    def test_live_database(self):
        db = sqlite3.connect(self.data / "bot.db")
        self.addCleanup(db.close)
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE t(x)")
        db.executemany("INSERT INTO t VALUES(?)", [(i,) for i in range(500)])
        db.commit()
        db.execute("INSERT INTO t VALUES(-1)")  # незавершённая запись в копию не попадает
        path, *_ = backup.create(self.job)
        backup.restore(path, self.root / "back")
        copy = sqlite3.connect(self.root / "back/data/bot.db")
        self.addCleanup(copy.close)
        self.assertEqual(copy.execute("SELECT count(*), min(x) FROM t").fetchone(), (500, 0))

    def test_damage_is_found(self):
        path, *_ = backup.create(self.job)
        body = bytearray(path.read_bytes())
        body[len(body) // 2] ^= 0xFF
        path.write_bytes(body)
        with self.assertRaises(backup.BackupError):
            backup.verify(path)
        path.write_bytes(bytes(body[: len(body) // 3]))
        with self.assertRaises(backup.BackupError):
            backup.verify(path)

    def test_foreign_archive_is_rejected(self):
        path = self.root / "x.tar.gz"
        with tarfile.open(path, "w:gz") as tar:
            tar.add(self.data / "a.txt", "../../evil")
        with self.assertRaises(backup.BackupError):
            backup.restore(path, self.root / "new")

    def test_restore_needs_empty_folder(self):
        path, *_ = backup.create(self.job)
        with self.assertRaises(backup.BackupError):
            backup.restore(path, self.data)
        self.assertEqual((self.data / "a.txt").read_text(encoding="utf-8"), "привет")

    def test_failure_leaves_no_partial_file(self):
        with mock.patch.object(backup, "verify", side_effect=backup.BackupError("плохо")), self.assertRaises(backup.BackupError):
            backup.create(self.job)
        self.assertEqual(list(self.job.target.iterdir()), [])

    def test_missing_source(self):
        self.job.sources = [self.root / "нет"]
        with self.assertRaises(backup.BackupError):
            backup.create(self.job)


class Rotation(Base):
    def test_rules(self):
        now = datetime(2027, 6, 30, 3)
        dates = [now - timedelta(days=i, hours=h) for i in range(200) for h in (0, 1)]
        kept = backup.to_keep(dates, {"daily": 7, "weekly": 4, "monthly": 6})
        self.assertIn(now, kept)
        self.assertLessEqual(len(kept), 17)
        self.assertTrue({now - timedelta(days=i) for i in range(7)} <= kept)
        self.assertEqual({d.month for d in kept}, {1, 2, 3, 4, 5, 6})

    def test_only_own_files_are_removed(self):
        self.job.keep = {"daily": 1, "weekly": 0, "monthly": 0}
        for day in (1, 2, 3):
            backup.create(self.job, datetime(2027, 1, day))
        other = self.job.target / "bot-other_2020-01-01_00-00-00.tar.gz"
        other.write_text("чужой")
        self.assertEqual(len(backup.rotate(self.job)), 2)
        self.assertEqual({p.name for p in self.job.target.iterdir()}, {"bot_2027-01-03_00-00-00.tar.gz", other.name})


class Config(Base):
    def test_example_is_valid(self):
        self.assertEqual(backup.read_config(Path(backup.__file__).with_name("backup.example.toml"))[0].name, "bot")

    def test_failed_job_does_not_stop_others(self):
        config = self.root / "backup.toml"
        config.write_text('[job.bad]\nsources=["нет"]\ntarget="out"\n[job.good]\nsources=["data"]\ntarget="out"\n', encoding="utf-8")
        with mock.patch.object(backup, "notify") as notify, mock.patch("sys.stderr"), mock.patch("sys.stdout"):
            self.assertEqual(backup.main(["-c", str(config), "run"]), 1)
        self.assertIn("bad", notify.call_args[0][0])
        self.assertEqual(len(list((self.root / "out").glob("good_*.tar.gz"))), 1)


if __name__ == "__main__":
    unittest.main()
