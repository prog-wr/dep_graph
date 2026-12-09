"""Сравнение порядка загрузки с реальным pip (только для проверки)."""

import argparse
import subprocess
import sys
import tempfile

from config import ConfigError, load_config
from graph import build_graph
from order import load_order
from repository import RepositoryError, make_source, normalize

MARKER = "Installing collected packages:"


def pip_order(package):
    """Установить пакет во временную папку и вернуть порядок установки pip."""
    with tempfile.TemporaryDirectory() as folder:
        command = [sys.executable, "-m", "pip", "install", "--target", folder,
                   "--ignore-installed", package]
        result = subprocess.run(command, capture_output=True, text=True)
    for line in result.stdout.splitlines():
        if line.startswith(MARKER):
            names = line[len(MARKER):].split(",")
            return [normalize(name.strip()) for name in names]
    raise RepositoryError("pip не сообщил порядок установки")


def violations(order, edges):
    """Найти связи, нарушающие порядок: зависимость стоит позже пакета."""
    position = {name: index for index, name in enumerate(order)}
    return [(package, dependency)
            for package, dependencies in edges.items()
            for dependency in dependencies
            if package in position and dependency in position
            and position[dependency] > position[package]]


def compare(ours, theirs, edges):
    """Сравнить два порядка загрузки и вернуть различия."""
    return {
        "only_ours": [name for name in ours if name not in theirs],
        "only_pip": [name for name in theirs if name not in ours],
        "violations": violations(theirs, edges),
        "same_order": ours == theirs,
    }


def format_report(ours, theirs, result):
    """Сформировать текстовый отчёт сравнения."""
    ok = "да" if not result["violations"] else "нет"
    return "\n".join([
        "Наш порядок: " + ", ".join(ours),
        "Порядок pip: " + ", ".join(theirs),
        "Только в нашем списке: " + (", ".join(result["only_ours"]) or "-"),
        "Только у pip: " + (", ".join(result["only_pip"]) or "-"),
        f"Порядок pip не нарушает наш граф: {ok}",
        "Порядки совпадают полностью: "
        + ("да" if result["same_order"] else "нет"),
    ])


def main(argv=None):
    """Сравнить порядок загрузки пакета из конфигурации с pip."""
    parser = argparse.ArgumentParser(description="Сравнение с pip")
    parser.add_argument("config", help="конфигурационный CSV-файл")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        if config["test_mode"]:
            raise RepositoryError("сравнение возможно только в реальном режиме")
        edges = build_graph(config["package"], make_source(config),
                            config["max_depth"]).edges
        ours, _ = load_order(config["package"], edges)
        theirs = pip_order(config["package"])
    except ConfigError as error:
        print(f"Ошибка конфигурации: {error}", file=sys.stderr)
        return 1
    except RepositoryError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1
    print(format_report(ours, theirs, compare(ours, theirs, edges)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
