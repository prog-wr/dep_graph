"""Визуализатор графа зависимостей: точка входа."""

import argparse
import sys

from config import ConfigError, load_config
from graph import build_graph, format_graph
from repository import RepositoryError, make_source


def main(argv=None):
    """Загрузить конфигурацию, построить и вывести граф зависимостей."""
    parser = argparse.ArgumentParser(description="Граф зависимостей пакета")
    parser.add_argument("config", nargs="?", default="config.csv",
                        help="конфигурационный CSV-файл")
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
    print(format_graph(config["package"], config["max_depth"], graph))
    return 0


if __name__ == "__main__":
    sys.exit(main())
