"""Визуализатор графа зависимостей: точка входа."""

import argparse
import sys

from config import ConfigError, load_config
from graph import build_graph, format_graph
from order import format_order, load_order
from repository import RepositoryError, make_source


def main(argv=None):
    """Загрузить конфигурацию, построить граф и вывести результат."""
    parser = argparse.ArgumentParser(description="Граф зависимостей пакета")
    parser.add_argument("config", nargs="?", default="config.csv",
                        help="конфигурационный CSV-файл")
    parser.add_argument("--order", action="store_true",
                        help="вывести порядок загрузки зависимостей")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        source = make_source(config)
        graph = build_graph(config["package"], source, config["max_depth"])
    except ConfigError as error:
        print(f"Ошибка конфигурации: {error}", file=sys.stderr)
        return 1
    except RepositoryError as error:
        print(f"Ошибка репозитория: {error}", file=sys.stderr)
        return 1
    root = config["package"]
    if args.order:
        order, cycles = load_order(root, graph.edges)
        print(format_order(root, order, cycles))
    else:
        print(format_graph(root, config["max_depth"], graph))
    return 0


if __name__ == "__main__":
    sys.exit(main())
