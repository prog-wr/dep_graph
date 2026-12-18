IN_PROGRESS = 1
DONE = 2


def load_order(root, edges):
    order, cycles = [], []
    state = {root: IN_PROGRESS}
    stack = [(root, iter(edges.get(root, [])))]
    while stack:
        package, children = stack[-1]
        child = next(children, None)
        if child is None:
            stack.pop()
            state[package] = DONE
            order.append(package)
        elif state.get(child) == IN_PROGRESS:
            cycles.append((package, child))
        elif child not in state:
            state[child] = IN_PROGRESS
            stack.append((child, iter(edges.get(child, []))))
    return order, cycles


def format_order(root, order, cycles):
    lines = [f"Порядок загрузки пакета {root}:"]
    for number, package in enumerate(order, start=1):
        lines.append(f"  {number}. {package}")
    for package, child in cycles:
        lines.append(f"Цикл: {package} -> {child} (связь пропущена)")
    return "\n".join(lines)
