 """Визуализатор графа зависимостей: точка входа."""

import argparse
import sys

from config import ConfigError, load_config
from diagram import RenderError, save_diagram
from graph import build_graph, format_graph
from order import format_order, load_order
from repository import RepositoryError, make_source


def parse_args(argv):
    """Разобрать аргументы командной строки."""
    parser = argparse.ArgumentParser(description="Граф зависимостей пакета")
    parser.add_argument("config", nargs="?", default="config.csv",
                        help="конфигурационный CSV-файл")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--order", action="store_true",
                      help="вывести порядок загрузки зависимостей")
    mode.add_argument("--d2", action="store_true",
                      help="вывести и сохранить диаграмму на языке D2")
    mode.add_argument("--visualize", action="store_true",
                      help="сохранить диаграмму D2 и изображение PNG")
    return parser.parse_args(argv)


def show(args, config, graph):
    """Вывести результат в выбранном режиме."""
    root = config["package"]
    if args.order:
        order, cycles = load_order(root, graph.edges)
        print(format_order(root, order, cycles))
    elif args.d2 or args.visualize:
        print(save_diagram(root, graph, config["output"], args.visualize))
        if args.visualize:
            print(f"Изображение сохранено: {config['output']}")
    else:
        print(format_graph(root, config["max_depth"], graph))


def main(argv=None):
    """Загрузить конфигурацию, построить граф и вывести результат."""
    args = parse_args(argv)
    try:
        config = load_config(args.config)
        source = make_source(config)
        graph = build_graph(config["package"], source, config["max_depth"])
        show(args, config, graph)
    except ConfigError as error:
        print(f"Ошибка конфигурации: {error}", file=sys.stderr)
        return 1
    except RepositoryError as error:
        print(f"Ошибка репозитория: {error}", file=sys.stderr)
        return 1
    except RenderError as error:
        print(f"Ошибка визуализации: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
