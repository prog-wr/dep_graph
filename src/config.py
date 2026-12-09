"""Загрузка и проверка конфигурации в формате CSV."""

import csv
import re
from pathlib import Path
from urllib.parse import urlparse

KEYS = ("package", "repo", "test_mode", "output", "max_depth")
FIELDS = 2
MIN_DEPTH = 1
MAX_DEPTH = 100
SCHEMES = ("http", "https")
BOOLEANS = {"true": True, "false": False}
PACKAGE_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
TEST_PACKAGE_RE = re.compile(r"[A-Z]+")
OUTPUT_RE = re.compile(r"[\w.-]+\.png", re.IGNORECASE)


class ConfigError(Exception):
    """Ошибка в конфигурационном файле."""


def read_rows(path):
    """Прочитать пары ключ-значение из CSV-файла."""
    try:
        with open(path, encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))
    except (OSError, UnicodeDecodeError, csv.Error) as error:
        raise ConfigError(f"не удалось прочитать '{path}': {error}") from None
    raw = {}
    for number, row in enumerate(rows, start=1):
        if not row or row[0].lstrip().startswith("#"):
            continue
        if len(row) != FIELDS:
            raise ConfigError(f"строка {number}: нужно 'ключ,значение'")
        key, value = row[0].strip(), row[1].strip()
        if key not in KEYS:
            raise ConfigError(f"строка {number}: неизвестный ключ '{key}'")
        if key in raw:
            raise ConfigError(f"строка {number}: ключ '{key}' повторяется")
        raw[key] = value
    return raw


def parse_bool(value):
    """Разобрать режим тестирования: true или false."""
    if value.lower() not in BOOLEANS:
        raise ConfigError(f"test_mode: '{value}' не true и не false")
    return BOOLEANS[value.lower()]


def parse_depth(value):
    """Разобрать максимальную глубину анализа."""
    try:
        depth = int(value)
    except ValueError:
        raise ConfigError(f"max_depth: '{value}' не целое число") from None
    if not MIN_DEPTH <= depth <= MAX_DEPTH:
        raise ConfigError(
            f"max_depth: нужно от {MIN_DEPTH} до {MAX_DEPTH}, получено {depth}"
        )
    return depth


def parse_package(value, test_mode):
    """Проверить имя пакета (в тестовом режиме — заглавные буквы)."""
    pattern = TEST_PACKAGE_RE if test_mode else PACKAGE_RE
    if not pattern.fullmatch(value):
        kind = "заглавные латинские буквы" if test_mode else "имя пакета pip"
        raise ConfigError(f"package: '{value}' не подходит, нужны {kind}")
    return value


def parse_repo(value, test_mode):
    """Проверить URL репозитория или путь к файлу тестового репозитория."""
    if test_mode:
        if not Path(value).is_file():
            raise ConfigError(f"repo: файл '{value}' не найден")
        return value
    url = urlparse(value)
    if url.scheme not in SCHEMES or not url.netloc:
        raise ConfigError(f"repo: '{value}' не URL вида http(s)://хост/путь")
    return value


def parse_output(value):
    """Проверить имя файла с изображением графа."""
    if not OUTPUT_RE.fullmatch(value):
        raise ConfigError(f"output: '{value}' не имя файла с расширением .png")
    return value


def load_config(path):
    """Загрузить конфигурацию и вернуть словарь проверенных параметров."""
    raw = read_rows(path)
    missing = [key for key in KEYS if not raw.get(key)]
    if missing:
        raise ConfigError("не заданы параметры: " + ", ".join(missing))
    test_mode = parse_bool(raw["test_mode"])
    return {
        "package": parse_package(raw["package"], test_mode),
        "repo": parse_repo(raw["repo"], test_mode),
        "test_mode": test_mode,
        "output": parse_output(raw["output"]),
        "max_depth": parse_depth(raw["max_depth"]),
    }
