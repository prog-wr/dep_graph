"""Визуализатор графа зависимостей: точка входа."""

import argparse
import sys

from config import ConfigError, load_config


def format_value(value):
    """Преобразовать значение параметра в текст."""
    return str(value).lower() if isinstance(value, bool) else str(value)


def main(argv=None):
    """Загрузить конфигурацию и вывести параметры в формате ключ-значение."""
    parser = argparse.ArgumentParser(description="Граф зависимостей пакета")
    parser.add_argument("config", nargs="?", default="config.csv",
                        help="конфигурационный CSV-файл")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except ConfigError as error:
        print(f"Ошибка конфигурации: {error}", file=sys.stderr)
        return 1
    for key, value in config.items():
        print(f"{key} = {format_value(value)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
