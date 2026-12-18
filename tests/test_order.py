import contextlib
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from main import main
from order import format_order, load_order


def run_main(*args):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        code = main(list(args))
    return code, output.getvalue()


class OrderTest(unittest.TestCase):

    def test_chain(self):
        edges = {"A": ["B"], "B": ["C"], "C": []}
        self.assertEqual(load_order("A", edges), (["C", "B", "A"], []))

    def test_diamond(self):
        edges = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
        order, cycles = load_order("A", edges)
        self.assertEqual(order, ["D", "B", "C", "A"])
        self.assertEqual(cycles, [])

    def test_cycle(self):
        edges = {"A": ["B"], "B": ["C"], "C": ["A"]}
        order, cycles = load_order("A", edges)
        self.assertEqual(order, ["C", "B", "A"])
        self.assertEqual(cycles, [("C", "A")])

    def test_self_loop(self):
        self.assertEqual(load_order("A", {"A": ["A"]}), (["A"], [("A", "A")]))

    def test_single(self):
        self.assertEqual(load_order("A", {"A": []}), (["A"], []))

    def test_unexpanded(self):
        self.assertEqual(load_order("A", {"A": ["B"]}), (["B", "A"], []))

    def test_format(self):
        text = format_order("A", ["B", "A"], [("B", "A")])
        self.assertIn("  1. B", text)
        self.assertIn("Цикл: B -> A", text)

    def test_cli_order(self):
        path = str(ROOT / "examples" / "test_config.csv")
        code, text = run_main(path, "--order")
        self.assertEqual(code, 0)
        names = [line.split(". ")[1] for line in text.splitlines()[1:]]
        self.assertEqual(names, ["D", "B", "E", "C", "A"])

    def test_cli_cycle(self):
        path = str(ROOT / "examples" / "cycle_config.csv")
        code, text = run_main(path, "--order")
        self.assertEqual(code, 0)
        self.assertIn("Цикл: C -> A", text)


if __name__ == "__main__":
    unittest.main()
