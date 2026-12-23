#!/usr/bin/env python3
"""Резервные копии, которые проверяют сами себя.

После создания архив читается заново и сверяется с исходными файлами по SHA-256.
Старые копии удаляются, только если новая прошла проверку.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import io
import json
import os
import re
import shutil
import sqlite3
import sys
import tarfile
import tempfile
import tomllib
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path, PurePosixPath

MANIFEST = "manifest.json"
STAMP = "%Y-%m-%d_%H-%M-%S"
SKIP = ["__pycache__", ".venv", "venv", "node_modules", "*.pyc", "*-journal", "*-wal", "*-shm"]


class BackupError(Exception):
    pass


@dataclass
class Job:
    name: str
    sources: list[Path]
    target: Path
    exclude: list[str] = field(default_factory=lambda: list(SKIP))
    keep: dict[str, int] = field(default_factory=lambda: {"daily": 7, "weekly": 4, "monthly": 6})


def read_config(path: Path) -> list[Job]:
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise BackupError(f"Нет файла настроек: {path}") from None
    except tomllib.TOMLDecodeError as e:
        raise BackupError(f"Ошибка в {path.name}: {e}") from None
    base, jobs = path.resolve().parent, []
    place = lambda value: (base / Path(value).expanduser()).resolve()
    for name, raw in data.get("job", {}).items():
        if not re.fullmatch(r"[\w-]+", name):
            raise BackupError(f"Имя «{name}»: только буквы, цифры, дефис и подчёркивание")
        for key in ("sources", "target"):
            if not raw.get(key):
                raise BackupError(f"В [job.{name}] не указано поле {key}")
        keep = {"daily": 7, "weekly": 4, "monthly": 6} | raw.get("keep", {})
        if set(keep) != {"daily", "weekly", "monthly"} or any(not isinstance(v, int) or v < 0 for v in keep.values()) or not any(keep.values()):
            raise BackupError(f"В [job.{name}.keep] нужны целые числа daily, weekly, monthly, хотя бы одно больше нуля")
        jobs.append(Job(name, [place(s) for s in raw["sources"]], place(raw["target"]), SKIP + raw.get("exclude", []), keep))
    if not jobs:
        raise BackupError("В настройках нет ни одного раздела [job.имя]")
    return jobs


def collect(job: Job) -> list[tuple[Path, str]]:
    """Список (файл, имя в архиве). Папка назначения внутрь копии не попадает."""
    skip = lambda name: any(fnmatch.fnmatch(name, mask) for mask in job.exclude)
    result, roots = [], set()
    for source in job.sources:
        if not source.exists():
            raise BackupError(f"Нет источника: {source}")
        root, n = source.name or "root", 2
        while root in roots:
            root, n = f"{source.name}-{n}", n + 1
        roots.add(root)
        if source.is_file():
            result.append((source, root))
            continue
        for folder, dirs, names in os.walk(source):
            here = Path(folder)
            dirs[:] = sorted(d for d in dirs if not skip(d) and (here / d).resolve() != job.target)
            for name in sorted(names):
                path = here / name
                if not skip(name) and path.is_file() and not path.is_symlink():
                    result.append((path, str(PurePosixPath(root, *path.relative_to(source).parts))))
    if not result:
        raise BackupError("В источниках нет файлов: проверьте пути и исключения")
    return result


def is_sqlite(path: Path) -> bool:
    with path.open("rb") as f:
        return f.read(16) == b"SQLite format 3\0"


def snapshot(path: Path, folder: Path) -> Path:
    """Согласованная копия базы SQLite: её можно делать, пока бот работает."""
    copy = folder / "db.sqlite"
    copy.unlink(missing_ok=True)
    source, target = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=30), sqlite3.connect(copy)
    try:
        source.backup(target)
        if (state := target.execute("PRAGMA integrity_check").fetchone()[0]) != "ok":
            raise BackupError(f"База {path} повреждена: {state}")
    except sqlite3.Error as e:
        raise BackupError(f"База {path} не читается: {e}") from None
    finally:
        source.close()
        target.close()
    return copy


class Hashing(io.RawIOBase):
    """Считает хеш ровно тех байтов, которые ушли в архив."""

    def __init__(self, file):
        self.file, self.hash = file, hashlib.sha256()

    def read(self, size=-1):
        chunk = self.file.read(size)
        self.hash.update(chunk)
        return chunk


def create(job: Job, now: datetime | None = None) -> tuple[Path, int, int]:
    now = now or datetime.now()
    files = collect(job)
    job.target.mkdir(parents=True, exist_ok=True)
    need, free = sum(p.stat().st_size for p, _ in files), shutil.disk_usage(job.target).free
    if need > free:
        raise BackupError(f"Мало места в {job.target}: нужно до {need >> 20} МБ, свободно {free >> 20} МБ")
    final = job.target / f"{job.name}_{now.strftime(STAMP)}.tar.gz"
    if final.exists():
        raise BackupError(f"Копия {final.name} уже есть")
    part, manifest = final.with_name(final.name + ".part"), {}
    try:
        with tempfile.TemporaryDirectory() as tmp, tarfile.open(part, "w:gz", compresslevel=6) as tar:
            for path, name in files:
                real = snapshot(path, Path(tmp)) if is_sqlite(path) else path
                with real.open("rb") as f:
                    info = tar.gettarinfo(arcname=name, fileobj=f)
                    info.mtime, reader = int(path.stat().st_mtime), Hashing(f)
                    try:
                        tar.addfile(info, reader)
                    except OSError as e:
                        raise BackupError(f"Файл {path} изменился или не прочитался во время копирования: {e}") from None
                manifest[name] = {"sha256": reader.hash.hexdigest(), "size": info.size}
            body = json.dumps({"job": job.name, "created": now.isoformat(timespec="seconds"), "files": manifest}, ensure_ascii=False, indent=1).encode()
            info = tarfile.TarInfo(MANIFEST)
            info.size = len(body)
            tar.addfile(info, io.BytesIO(body))
        os.chmod(part, 0o600)  # в копии бывают токены и персональные данные
        count = verify(part)
        os.replace(part, final)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    return final, count, final.stat().st_size


def verify(archive: Path) -> int:
    """Читает архив целиком и сверяет каждый файл со списком. Возвращает число файлов."""
    found, manifest = {}, None
    try:
        with tarfile.open(archive, "r:gz") as tar:
            for member in tar:
                body = tar.extractfile(member)
                if member.name == MANIFEST:
                    manifest = json.load(body)["files"]
                    continue
                h = hashlib.sha256()
                while chunk := body.read(1 << 20):
                    h.update(chunk)
                found[member.name] = {"sha256": h.hexdigest(), "size": member.size}
    except (tarfile.TarError, OSError, EOFError, ValueError, KeyError) as e:
        raise BackupError(f"Архив {archive.name} повреждён: {e}") from None
    if manifest is None:
        raise BackupError(f"В архиве {archive.name} нет списка файлов")
    if bad := sorted(n for n in manifest.keys() | found.keys() if manifest.get(n) != found.get(n)):
        raise BackupError(f"Архив {archive.name} не совпадает со списком: {', '.join(bad[:5])}")
    return len(found)


def restore(archive: Path, folder: Path) -> int:
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise BackupError(f"{folder} не пустая. Укажите новую папку, чтобы ничего не перезаписать")
    count = verify(archive)
    folder.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(folder, members=[m for m in tar if m.name != MANIFEST], filter="data")
    return count


def archives(job: Job) -> list[tuple[datetime, Path]]:
    pattern, found = re.compile(re.escape(job.name) + r"_(\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d)\.tar\.gz"), []
    for path in job.target.glob("*.tar.gz") if job.target.is_dir() else []:
        if m := pattern.fullmatch(path.name):
            found.append((datetime.strptime(m[1], STAMP), path))
    return sorted(found, reverse=True)


def to_keep(dates: list[datetime], keep: dict[str, int]) -> set[datetime]:
    """Последняя копия каждого из N последних дней, недель и месяцев. Самая новая остаётся всегда."""
    dates, chosen = sorted(dates, reverse=True), set()
    chosen.update(dates[:1])
    for rule, form in (("daily", "%Y-%m-%d"), ("weekly", "%G-%V"), ("monthly", "%Y-%m")):
        periods: dict[str, datetime] = {}
        for d in dates:
            periods.setdefault(d.strftime(form), d)
        chosen.update(list(periods.values())[: keep[rule]])
    return chosen


def rotate(job: Job) -> list[Path]:
    items = archives(job)
    chosen = to_keep([d for d, _ in items], job.keep)
    extra = [p for d, p in items if d not in chosen]
    for path in extra:
        path.unlink()
    return extra


def notify(text: str) -> None:
    """Сообщение в Telegram, если заданы BACKUP_TG_TOKEN и BACKUP_TG_CHAT."""
    token, chat = os.environ.get("BACKUP_TG_TOKEN"), os.environ.get("BACKUP_TG_CHAT")
    if not (token and chat):
        return
    request = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", json.dumps({"chat_id": chat, "text": text[:4000]}).encode(), {"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(request, timeout=15).close()
    except (OSError, ValueError) as e:
        # адрес с токеном в вывод не попадает
        print(f"Сообщение в Telegram не ушло: {type(e).__name__}", file=sys.stderr)


def size(n: int) -> str:
    return f"{n / 1048576:.1f} МБ".replace(".", ",") if n >= 104858 else f"{n / 1024:.0f} КБ"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="backup", description="Резервные копии с проверкой и чисткой старых.")
    parser.add_argument("-c", "--config", type=Path, default=Path("backup.toml"), help="файл настроек (по умолчанию backup.toml)")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="сделать копии")
    run.add_argument("jobs", nargs="*", help="имена заданий, по умолчанию все")
    commands.add_parser("list", help="показать копии")
    commands.add_parser("verify", help="проверить архив").add_argument("archive", type=Path)
    back = commands.add_parser("restore", help="развернуть архив в новую папку")
    back.add_argument("archive", type=Path)
    back.add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            print(f"Архив цел, файлов: {verify(args.archive)}")
            return 0
        if args.command == "restore":
            print(f"Восстановлено файлов: {restore(args.archive, args.folder)}, папка {args.folder}")
            return 0
        jobs = read_config(args.config)
        if args.command == "list":
            for job in jobs:
                items = archives(job)
                print(f"{job.name}: копий {len(items)}, {job.target}")
                print(*(f"  {d:%d.%m.%Y %H:%M}  {size(p.stat().st_size):>10}  {p.name}" for d, p in items), sep="\n", end="\n" if items else "")
            return 0
        if unknown := set(args.jobs) - {j.name for j in jobs}:
            raise BackupError(f"Нет такого задания: {', '.join(sorted(unknown))}")
    except BackupError as e:
        print(f"Ошибка: {e}", file=sys.stderr)
        return 1
    failed = []
    for job in jobs:
        if args.jobs and job.name not in args.jobs:
            continue
        try:
            path, count, weight = create(job)
            print(f"{job.name}: файлов {count}, {size(weight)}, проверено\n  {path}")
            if old := rotate(job):
                print(f"  старых копий удалено: {len(old)}")
        except (BackupError, OSError) as e:
            failed.append(f"{job.name}: {e}")
            print(f"Ошибка: {failed[-1]}", file=sys.stderr)
    if failed:
        notify("Резервная копия не сделана\n" + "\n".join(failed))
    return 1 if failed else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")  # старая консоль Windows знает не все знаки
    sys.exit(main())
