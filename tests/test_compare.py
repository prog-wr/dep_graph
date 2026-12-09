"""Тесты сравнения с pip."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from compare import compare, format_report, main, pip_order  # noqa: E402
from repository import RepositoryError  # noqa: E402


def fake_run(text):
    """Создать имитацию результата запуска pip."""
    return SimpleNamespace(stdout=text, stderr="")


class CompareTest(unittest.TestCase):
    """Проверка разбора вывода pip и сравнения порядков."""

    @mock.patch("compare.subprocess.run")
    def test_pip_order(self, run):
        """Порядок установки берётся из строки pip."""
        run.return_value = fake_run(
            "x\nInstalling collected packages: b, A_pkg, c\nDone\n")
        self.assertEqual(pip_order("c"), ["b", "a-pkg", "c"])

    @mock.patch("compare.subprocess.run")
    def test_no_marker(self, run):
        """Без строки об установке возникает ошибка."""
        run.return_value = fake_run("ничего\n")
        with self.assertRaises(RepositoryError):
            pip_order("c")

    def test_compare(self):
        """Различия в составе и нарушения порядка находятся."""
        edges = {"A": ["B", "C"], "B": [], "C": []}
        result = compare(["B", "C", "A"], ["A", "B"], edges)
        self.assertEqual(result["only_ours"], ["C"])
        self.assertEqual(result["only_pip"], [])
        self.assertEqual(result["violations"], [("A", "B")])
        self.assertFalse(result["same_order"])

    def test_report(self):
        """Отчёт содержит оба порядка и итоги."""
        edges = {"A": ["B"], "B": []}
        result = compare(["B", "A"], ["B", "A"], edges)
        text = format_report(["B", "A"], ["B", "A"], result)
        self.assertIn("Наш порядок: B, A", text)
        self.assertIn("не нарушает наш граф: да", text)
        self.assertIn("совпадают полностью: да", text)

    def test_test_mode_rejected(self):
        """В тестовом режиме сравнение невозможно."""
        path = str(ROOT / "examples" / "test_config.csv")
        self.assertEqual(main([path]), 1)


if __name__ == "__main__":
    unittest.main()
