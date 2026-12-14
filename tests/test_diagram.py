"""Тесты диаграммы D2 и отрисовки."""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from diagram import RenderError, render_png, to_d2
from graph import build_graph
from main import main

DIAMOND = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}


def graph_of(repo, depth):
    """Построить граф по словарю репозитория."""
    return build_graph("A", repo.__getitem__, depth)


def make_config(repo_name, output, depth):
    """Создать текст конфигурации тестового режима с абсолютным путём."""
    repo = ROOT / "examples" / repo_name
    return (f"package,A\nrepo,{repo}\ntest_mode,true\n"
            f"output,{output}\nmax_depth,{depth}\n")


def run_in_folder(config_text, *flags):
    """Запустить main во временной папке и вернуть код, вывод и файлы."""
    output = io.StringIO()
    with tempfile.TemporaryDirectory() as folder:
        old = os.getcwd()
        os.chdir(folder)
        try:
            Path("config.csv").write_text(config_text, encoding="utf-8")
            with contextlib.redirect_stdout(output):
                code = main(["config.csv", *flags])
            files = sorted(os.listdir(folder))
        finally:
            os.chdir(old)
    return code, output.getvalue(), files


class D2Test(unittest.TestCase):
    """Проверка текста на языке D2."""

    def test_edges(self):
        """Все связи графа есть в диаграмме."""
        text = to_d2("A", graph_of(DIAMOND, 5))
        for edge in ("A -> B", "A -> C", "B -> D", "C -> D"):
            quoted = " -> ".join(f'"{name}"' for name in edge.split(" -> "))
            self.assertIn(quoted, text)

    def test_root_style(self):
        """Корень выделен цветом."""
        text = to_d2("A", graph_of(DIAMOND, 5))
        self.assertIn('"A": {style.fill:', text)

    def test_truncated_dashed(self):
        """Нераскрытые вершины нарисованы пунктиром."""
        text = to_d2("A", graph_of(DIAMOND, 1))
        self.assertIn('"B": {style.stroke-dash: 4}', text)

    def test_single_node(self):
        """Одиночная вершина объявляется без связей."""
        text = to_d2("A", graph_of({"A": []}, 3))
        self.assertIn('"A": {style.fill:', text)
        self.assertNotIn("->", text)

    def test_cycle(self):
        """Цикл отображается связью, замыкающей контур."""
        text = to_d2("A", graph_of({"A": ["B"], "B": ["A"]}, 9))
        self.assertIn('"B" -> "A"', text)

    def test_dotted_name(self):
        """Имена с точкой заключаются в кавычки."""
        graph = build_graph("a.b", {"a.b": []}.__getitem__, 2)
        self.assertIn('"a.b"', to_d2("a.b", graph))


class RenderTest(unittest.TestCase):
    """Проверка отрисовки через d2."""

    @mock.patch("diagram.subprocess.run")
    @mock.patch("diagram.shutil.which", return_value="/bin/d2")
    def test_render(self, which, run):
        """Программа d2 вызывается с входным и выходным файлами."""
        run.return_value = SimpleNamespace(returncode=0, stderr="")
        render_png("g.d2", "g.png")
        self.assertEqual(run.call_args[0][0], ["/bin/d2", "g.d2", "g.png"])

    @mock.patch("diagram.shutil.which", return_value=None)
    def test_no_d2(self, which):
        """Без программы d2 выдаётся понятная ошибка."""
        with self.assertRaises(RenderError):
            render_png("g.d2", "g.png")

    @mock.patch("diagram.subprocess.run")
    @mock.patch("diagram.shutil.which", return_value="/bin/d2")
    def test_failure(self, which, run):
        """Ошибка d2 превращается в RenderError."""
        run.return_value = SimpleNamespace(returncode=1, stderr="плохо")
        with self.assertRaises(RenderError):
            render_png("g.d2", "g.png")


class CliTest(unittest.TestCase):
    """Проверка режимов командной строки."""

    def test_d2_mode(self):
        """Режим --d2 выводит текст и сохраняет файл .d2."""
        config = make_config("repo_cycle.txt", "cycle.png", 10)
        code, text, files = run_in_folder(config, "--d2")
        self.assertEqual(code, 0)
        self.assertIn('"C" -> "A"', text)
        self.assertEqual(files, ["config.csv", "cycle.d2"])

    @mock.patch("diagram.subprocess.run")
    @mock.patch("diagram.shutil.which", return_value="/bin/d2")
    def test_visualize_mode(self, which, run):
        """Режим --visualize вызывает отрисовку PNG."""
        run.return_value = SimpleNamespace(returncode=0, stderr="")
        config = make_config("repo_diamond.txt", "diamond.png", 1)
        code, text, _ = run_in_folder(config, "--visualize")
        self.assertEqual(code, 0)
        self.assertIn("Изображение сохранено: diamond.png", text)
        self.assertEqual(run.call_args[0][0][2], "diamond.png")

    @mock.patch("diagram.shutil.which", return_value=None)
    def test_visualize_without_d2(self, which):
        """Без d2 режим --visualize завершается ошибкой."""
        config = make_config("repo_diamond.txt", "diamond.png", 1)
        code, _, _ = run_in_folder(config, "--visualize")
        self.assertEqual(code, 1)

    def test_examples_exist(self):
        """Примеры диаграмм для трёх пакетов лежат в examples/d2."""
        names = sorted(p.name for p in (ROOT / "examples" / "d2").glob("*.d2"))
        self.assertEqual(names, ["flask.d2", "httpx.d2", "requests.d2"])


if __name__ == "__main__":
    unittest.main()
