from collections import deque, namedtuple

Graph = namedtuple("Graph", "edges depths truncated")


def build_graph(root, get_dependencies, max_depth):
    depths = {root: 0}
    edges = {}
    truncated = set()
    queue = deque([root])
    while queue:
        package = queue.popleft()
        if depths[package] >= max_depth:
            edges[package] = []
            truncated.add(package)
            continue
        edges[package] = get_dependencies(package)
        for name in edges[package]:
            if name not in depths:
                depths[name] = depths[package] + 1
                queue.append(name)
    return Graph(edges, depths, truncated)


def format_graph(root, max_depth, graph):
    lines = [f"Граф зависимостей пакета {root} (глубина до {max_depth}):"]
    for package, dependencies in graph.edges.items():
        depth = graph.depths[package]
        if package in graph.truncated:
            tail = "(глубина достигнута, зависимости не раскрыты)"
        else:
            tail = "-> " + (", ".join(dependencies) or "(нет зависимостей)")
        lines.append(f"  [{depth}] {package} {tail}")
    return "\n".join(lines)
