"""Тесты загрузки конфигурации."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from config import ConfigError, load_config  # noqa: E402

GOOD = (
    "package,requests\nrepo,https://pypi.org/pypi/\n"
    "test_mode,false\noutput,graph.png\nmax_depth,3\n"
)


def load_text(text):
    """Записать текст во временный файл и загрузить его как конфигурацию."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "config.csv"
        path.write_text(text, encoding="utf-8")
        return load_config(path)


def replace(key, value):
    """Вернуть корректную конфигурацию с заменой одной строки."""
    lines = [line for line in GOOD.splitlines() if not line.startswith(key)]
    return "\n".join(lines + [f"{key},{value}"]) + "\n"


class ConfigTest(unittest.TestCase):
    """Проверка параметров и сообщений об ошибках."""

    def test_valid(self):
        """Корректная конфигурация загружается."""
        config = load_text(GOOD)
        self.assertEqual(config["package"], "requests")
        self.assertFalse(config["test_mode"])
        self.assertEqual(config["max_depth"], 3)

    def test_examples(self):
        """Примеры из папки examples корректны."""
        for name in ("config.csv", "test_config.csv"):
            with self.subTest(name=name):
                load_config(ROOT / "examples" / name)

    def test_test_mode(self):
        """В тестовом режиме нужны файл и заглавное имя пакета."""
        config = load_config(ROOT / "examples" / "test_config.csv")
        self.assertTrue(config["test_mode"])
        self.assertEqual(config["package"], "A")

    def test_comments_and_spaces(self):
        """Комментарии и пробелы вокруг значений допустимы."""
        config = load_text("# комментарий\n\n" + GOOD.replace(",", " , "))
        self.assertEqual(config["output"], "graph.png")

    def test_invalid_values(self):
        """Неверные значения параметров отклоняются."""
        cases = [
            ("package", "-bad"), ("package", "a b"),
            ("repo", "pypi.org"), ("repo", "ftp://host/x"),
            ("test_mode", "yes"), ("output", "graph.jpg"),
            ("output", "dir/graph.png"), ("max_depth", "0"),
            ("max_depth", "abc"), ("max_depth", "101"),
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                with self.assertRaises(ConfigError):
                    load_text(replace(key, value))

    def test_test_mode_errors(self):
        """В тестовом режиме проверяются файл и имя пакета."""
        text = replace("test_mode", "true")
        with self.assertRaises(ConfigError):
            load_text(text)
        text = text.replace("https://pypi.org/pypi/", "examples/test_repo.txt")
        with self.assertRaises(ConfigError):
            load_text(text)

    def test_file_errors(self):
        """Ошибки структуры файла выявляются."""
        cases = [
            "package,a\n", GOOD + "package,b\n", GOOD + "color,red\n",
            GOOD + "lonely\n", GOOD + "a,b,c\n", replace("repo", ""),
        ]
        for text in cases:
            with self.subTest(text=text), self.assertRaises(ConfigError):
                load_text(text)

    def test_missing_file(self):
        """Отсутствующий файл конфигурации вызывает ошибку."""
        with self.assertRaises(ConfigError):
            load_config("no_such_file.csv")


if __name__ == "__main__":
    unittest.main()
