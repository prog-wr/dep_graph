"""Визуализатор графа зависимостей: точка входа."""

import argparse
import sys

from config import ConfigError, load_config
from repository import RepositoryError, get_dependencies


def main(argv=None):
    """Загрузить конфигурацию и вывести прямые зависимости пакета."""
    parser = argparse.ArgumentParser(description="Граф зависимостей пакета")
    parser.add_argument("config", nargs="?", default="config.csv",
                        help="конфигурационный CSV-файл")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        if config["test_mode"]:
            raise RepositoryError("тестовый режим появится на этапе 3")
        dependencies = get_dependencies(config["package"], config["repo"])
    except ConfigError as error:
        print(f"Ошибка конфигурации: {error}", file=sys.stderr)
        return 1
    except RepositoryError as error:
        print(f"Ошибка репозитория: {error}", file=sys.stderr)
        return 1
    print(f"Прямые зависимости пакета {config['package']}:")
    for name in dependencies:
        print(f"  {name}")
    if not dependencies:
        print("  (нет зависимостей)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
