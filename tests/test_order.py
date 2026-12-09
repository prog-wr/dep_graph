"""Тесты порядка загрузки."""

import contextlib
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from main import main  # noqa: E402
from order import format_order, load_order  # noqa: E402


def run_main(*args):
    """Запустить main и вернуть код возврата и вывод."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = main(list(args))
    return code, output.getvalue()


class OrderTest(unittest.TestCase):
    """Проверка порядка загрузки."""

    def test_chain(self):
        """Цепочка загружается с конца."""
        edges = {"A": ["B"], "B": ["C"], "C": []}
        self.assertEqual(load_order("A", edges), (["C", "B", "A"], []))

    def test_diamond(self):
        """Общая зависимость загружается раньше всех и один раз."""
        edges = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
        order, cycles = load_order("A", edges)
        self.assertEqual(order, ["D", "B", "C", "A"])
        self.assertEqual(cycles, [])

    def test_cycle(self):
        """Цикл не зацикливает обход, связь пропускается."""
        edges = {"A": ["B"], "B": ["C"], "C": ["A"]}
        order, cycles = load_order("A", edges)
        self.assertEqual(order, ["C", "B", "A"])
        self.assertEqual(cycles, [("C", "A")])

    def test_self_loop(self):
        """Зависимость от самого себя считается циклом."""
        self.assertEqual(load_order("A", {"A": ["A"]}), (["A"], [("A", "A")]))

    def test_single(self):
        """Пакет без зависимостей загружается один."""
        self.assertEqual(load_order("A", {"A": []}), (["A"], []))

    def test_unexpanded(self):
        """Пакеты без записи в графе считаются листьями."""
        self.assertEqual(load_order("A", {"A": ["B"]}), (["B", "A"], []))

    def test_format(self):
        """Вывод содержит номера и сообщения о циклах."""
        text = format_order("A", ["B", "A"], [("B", "A")])
        self.assertIn("  1. B", text)
        self.assertIn("Цикл: B -> A", text)

    def test_cli_order(self):
        """Режим --order выводит порядок загрузки."""
        path = str(ROOT / "examples" / "test_config.csv")
        code, text = run_main(path, "--order")
        self.assertEqual(code, 0)
        names = [line.split(". ")[1] for line in text.splitlines()[1:]]
        self.assertEqual(names, ["D", "B", "E", "C", "A"])

    def test_cli_cycle(self):
        """В режиме --order сообщается о цикле."""
        path = str(ROOT / "examples" / "cycle_config.csv")
        code, text = run_main(path, "--order")
        self.assertEqual(code, 0)
        self.assertIn("Цикл: C -> A", text)


if __name__ == "__main__":
    unittest.main()
