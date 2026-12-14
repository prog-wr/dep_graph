"""Диаграмма графа зависимостей на языке D2 и отрисовка в PNG."""

import shutil
import subprocess
from pathlib import Path

ROOT_STYLE = 'style.fill: "#cfe8ff"'
CUT_STYLE = "style.stroke-dash: 4"
HINT = "установите d2: brew install d2 или https://d2lang.com/tour/install"


class RenderError(Exception):
    """Ошибка построения или отрисовки диаграммы."""


def quote(name):
    """Заключить имя пакета в кавычки (точка в D2 разделяет вложенность)."""
    return f'"{name}"'


def node_line(package, root, graph):
    """Сформировать строку объявления вершины с оформлением."""
    styles = []
    if package == root:
        styles.append(ROOT_STYLE)
    if package in graph.truncated:
        styles.append(CUT_STYLE)
    if not styles:
        return quote(package)
    return f"{quote(package)}: {{{'; '.join(styles)}}}"


def to_d2(root, graph):
    """Сформировать текст диаграммы на языке D2."""
    lines = ["direction: right", ""]
    lines += [node_line(package, root, graph) for package in graph.edges]
    lines.append("")
    for package, dependencies in graph.edges.items():
        lines += [f"{quote(package)} -> {quote(item)}" for item in dependencies]
    return "\n".join(lines) + "\n"


def d2_path(output):
    """Вернуть путь к файлу D2 рядом с изображением."""
    return Path(output).with_suffix(".d2")


def render_png(source, output):
    """Отрисовать файл D2 в PNG с помощью программы d2."""
    executable = shutil.which("d2")
    if executable is None:
        raise RenderError(f"программа d2 не найдена, {HINT}")
    result = subprocess.run([executable, str(source), str(output)],
                            capture_output=True, text=True)
    if result.returncode:
        raise RenderError("d2 завершился с ошибкой: "
                          + result.stderr.strip()[-300:])


def save_diagram(root, graph, output, render):
    """Сохранить диаграмму D2, при необходимости PNG, и вернуть её текст."""
    text = to_d2(root, graph)
    try:
        d2_path(output).write_text(text, encoding="utf-8")
    except OSError as error:
        raise RenderError(f"не удалось сохранить D2: {error}") from None
    if render:
        render_png(d2_path(output), output)
    return text
