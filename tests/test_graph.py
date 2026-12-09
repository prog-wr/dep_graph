"""Тесты построения графа и тестового репозитория."""

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from config import load_config  # noqa: E402
from graph import build_graph, format_graph  # noqa: E402
from repository import (  # noqa: E402
    RepositoryError, load_test_repo, lookup_dependencies, make_source)

CHAIN = {"A": ["B"], "B": ["C"], "C": ["D"], "D": []}
DIAMOND = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}


def graph_of(repo, depth, root="A"):
    """Построить граф по словарю репозитория."""
    return build_graph(root, repo.__getitem__, depth)


class GraphTest(unittest.TestCase):
    """Проверка обхода BFS."""

    def test_chain_depth(self):
        """Глубина ограничивает обход цепочки."""
        graph = graph_of(CHAIN, 2)
        self.assertEqual(list(graph.edges), ["A", "B", "C"])
        self.assertEqual(graph.truncated, {"C"})
        self.assertEqual(graph.depths["C"], 2)

    def test_full_chain(self):
        """При большой глубине обход доходит до конца."""
        graph = graph_of(CHAIN, 10)
        self.assertEqual(list(graph.edges), ["A", "B", "C", "D"])
        self.assertEqual(graph.truncated, set())

    def test_depth_one(self):
        """Глубина 1 раскрывает только корень."""
        graph = graph_of(DIAMOND, 1)
        self.assertEqual(graph.edges["A"], ["B", "C"])
        self.assertEqual(graph.truncated, {"B", "C"})

    def test_bfs_order(self):
        """Пакеты обходятся по уровням."""
        graph = graph_of(DIAMOND, 5)
        self.assertEqual(list(graph.edges), ["A", "B", "C", "D"])

    def test_shared_dependency_once(self):
        """Общая зависимость запрашивается один раз."""
        calls = []

        def source(package):
            calls.append(package)
            return DIAMOND[package]

        build_graph("A", source, 5)
        self.assertEqual(sorted(calls), ["A", "B", "C", "D"])

    def test_cycle(self):
        """Цикл не приводит к бесконечному обходу."""
        repo = {"A": ["B"], "B": ["C"], "C": ["A"]}
        graph = graph_of(repo, 100)
        self.assertEqual(list(graph.edges), ["A", "B", "C"])
        self.assertEqual(graph.edges["C"], ["A"])

    def test_self_loop(self):
        """Пакет, зависящий от себя, обрабатывается один раз."""
        graph = graph_of({"A": ["A"]}, 5)
        self.assertEqual(graph.edges, {"A": ["A"]})

    def test_no_dependencies(self):
        """Пакет без зависимостей даёт граф из одной вершины."""
        graph = graph_of({"A": []}, 3)
        self.assertEqual(graph.edges, {"A": []})

    def test_format(self):
        """Текстовое представление содержит глубину и связи."""
        text = format_graph("A", 1, graph_of(DIAMOND, 1))
        self.assertIn("[0] A -> B, C", text)
        self.assertIn("[1] B (глубина достигнута", text)


class TestRepoTest(unittest.TestCase):
    """Проверка тестового репозитория."""

    def test_example(self):
        """Пример из examples загружается."""
        repo = load_test_repo(ROOT / "examples" / "test_repo.txt")
        self.assertEqual(repo["C"], ["D", "E"])
        self.assertEqual(repo["D"], [])

    def test_cycle_example(self):
        """Тестовый режим по конфигурации обходит цикл."""
        config = load_config(ROOT / "examples" / "cycle_config.csv")
        graph = build_graph("A", make_source(config), config["max_depth"])
        self.assertEqual(list(graph.edges), ["A", "B", "C"])

    def test_diamond_example(self):
        """Конфигурация с глубиной 1 раскрывает только корень."""
        config = load_config(ROOT / "examples" / "diamond_config.csv")
        graph = build_graph("A", make_source(config), config["max_depth"])
        self.assertEqual(graph.truncated, {"B", "C"})

    def test_bad_files(self):
        """Неверные файлы тестового репозитория отклоняются."""
        cases = ["A B", "a: B\nB:", "A: b\n", "A: B\n", "A:\nA:\n", "A: A B\n"]
        for text in cases:
            with self.subTest(text=text):
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / "repo.txt"
                    path.write_text(text, encoding="utf-8")
                    with self.assertRaises(RepositoryError):
                        load_test_repo(path)

    def test_missing_file(self):
        """Отсутствующий файл вызывает ошибку."""
        with self.assertRaises(RepositoryError):
            load_test_repo("no_such_repo.txt")

    def test_unknown_package(self):
        """Запрос неописанного пакета вызывает ошибку."""
        with self.assertRaises(RepositoryError):
            lookup_dependencies("Z", {"A": []})

    @mock.patch("repository.urlopen")
    def test_real_source(self, urlopen):
        """Реальный режим запрашивает зависимости у репозитория."""
        body = {"info": {"requires_dist": ["idna>=2"]}}
        urlopen.return_value = io.BytesIO(json.dumps(body).encode("utf-8"))
        config = {"test_mode": False, "repo": "https://pypi.org/pypi/"}
        self.assertEqual(make_source(config)("requests"), ["idna"])


if __name__ == "__main__":
    unittest.main()
