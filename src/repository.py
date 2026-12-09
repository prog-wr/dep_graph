"""Получение прямых зависимостей пакета из репозитория PyPI."""

import json
import re
from functools import partial
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin
from urllib.request import urlopen

TIMEOUT = 15
NOT_FOUND = 404
NAME_RE = re.compile(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
EXTRA_RE = re.compile(r"\bextra\s*==")
SEPARATORS = re.compile(r"[-_.]+")
TEST_NAME_RE = re.compile(r"[A-Z]+")


class RepositoryError(Exception):
    """Ошибка получения данных из репозитория."""


def normalize(name):
    """Привести имя пакета к каноничному виду PEP 503."""
    return SEPARATORS.sub("-", name).lower()


def parse_requirement(line):
    """Вернуть имя пакета из строки зависимости или None для extra."""
    requirement, _, marker = line.partition(";")
    if EXTRA_RE.search(marker):
        return None
    match = NAME_RE.match(requirement)
    if match is None:
        raise RepositoryError(f"не разобрана зависимость '{line}'")
    return normalize(match.group(1))


def fetch_json(url):
    """Скачать и разобрать JSON-документ по адресу url."""
    try:
        with urlopen(url, timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code == NOT_FOUND:
            raise RepositoryError("пакет не найден в репозитории") from None
        raise RepositoryError(f"ошибка HTTP {error.code}") from None
    except (URLError, TimeoutError, OSError) as error:
        raise RepositoryError(f"репозиторий недоступен: {error}") from None
    except ValueError:
        raise RepositoryError("репозиторий вернул неверный JSON") from None


def get_dependencies(package, repo):
    """Вернуть отсортированный список прямых зависимостей пакета."""
    url = urljoin(repo.rstrip("/") + "/", quote(package) + "/json")
    data = fetch_json(url)
    info = data.get("info") if isinstance(data, dict) else None
    if not isinstance(info, dict):
        raise RepositoryError("в ответе нет раздела info")
    lines = info.get("requires_dist") or []
    names = {parse_requirement(line) for line in lines}
    names.discard(None)
    names.discard(normalize(package))
    return sorted(names)


def parse_test_line(line, number):
    """Разобрать строку тестового репозитория вида 'A: B C'."""
    name, colon, rest = line.partition(":")
    name, dependencies = name.strip(), rest.split()
    names = [name] + dependencies
    if not colon or not all(TEST_NAME_RE.fullmatch(item) for item in names):
        raise RepositoryError(
            f"строка {number}: нужен вид 'A: B C' с заглавными буквами")
    return name, sorted(set(dependencies))


def load_test_repo(path):
    """Загрузить граф тестового репозитория из текстового файла."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise RepositoryError(
            f"не удалось прочитать '{path}': {error}") from None
    repo = {}
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, dependencies = parse_test_line(line, number)
        if name in repo:
            raise RepositoryError(f"строка {number}: '{name}' описан дважды")
        repo[name] = dependencies
    for name, dependencies in repo.items():
        for item in dependencies:
            if item not in repo:
                raise RepositoryError(
                    f"'{name}' зависит от неописанного '{item}'")
    return repo


def lookup_dependencies(package, repo):
    """Вернуть зависимости пакета из тестового репозитория."""
    if package not in repo:
        raise RepositoryError(f"пакет '{package}' не описан в репозитории")
    return repo[package]


def make_source(config):
    """Вернуть функцию получения зависимостей для режима из конфигурации."""
    if config["test_mode"]:
        return partial(lookup_dependencies, repo=load_test_repo(config["repo"]))
    return partial(get_dependencies, repo=config["repo"])
