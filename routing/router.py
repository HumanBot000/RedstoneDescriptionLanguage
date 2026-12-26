"""A* routing, one net after the other."""
import heapq
from collections import Counter, deque
from itertools import count

from cells.cell import Cell, Coord
from models.netlist import Net, Netlist, PinRef
from routing.grid import Grid
from routing.moves import Node, neighbors


ATTEMPTS_PER_NET = 40


class RoutingError(Exception):
    pass


def distance(a: Coord, b: Coord) -> int:
    return max(abs(a[0] - b[0]) + abs(a[2] - b[2]), abs(a[1] - b[1]))


def find_path(net: str, tree: dict[Coord, Node], target: Coord, grid: Grid,
              penalty: float, history: Counter) -> Node:
    """Cheapest way from any dust of the tree to the target.

    Running into other nets is allowed but expensive.
    """
    order = count()  # tie breaker for the heap
    queue = [(distance(n.pos, target), next(order), 0.0, n) for n in tree.values()]
    heapq.heapify(queue)
    seen: dict[Coord, list[tuple[float, int]]] = {}

    while queue:
        _, _, cost, node = heapq.heappop(queue)
        # the pin behind the target takes one more step of signal
        if node.pos == target and node.strength > 1:
            return node
        # skip if we were here before, at least as cheap and as strong
        entries = seen.setdefault(node.pos, [])
        if any(c <= cost and s >= node.strength for c, s in entries):
            continue
        entries.append((cost, node.strength))

        for nxt, step_cost in neighbors(node, net, grid, tree):
            total = cost + step_cost + penalty * len(nxt.victims) + history[nxt.pos]
            heapq.heappush(queue, (total + distance(nxt.pos, target), next(order), total, nxt))

    raise RoutingError(f"Net '{net}': no path to {target}")


def pin_access(pin: PinRef, cells: dict[str, Cell], origins: dict[str, Coord], step: int) -> Coord:
    x, y, z = (o + p for o, p in zip(origins[pin.component], cells[pin.component].pins[pin.port]))
    return (x, y, z + step)


def route_net(net: Net, cells, origins, grid: Grid, penalty: float,
              history: Counter) -> list[Node]:
    start = pin_access(net.driver, cells, origins, +1)
    tree = {start: Node(start, cells[net.driver.component].output_strength - 1)}

    targets = [pin_access(sink, cells, origins, -1) for sink in net.sinks]
    for target in sorted(targets, key=lambda t: distance(start, t)):
        for node in find_path(net.name, tree, target, grid, penalty, history).chain():
            if node.pos in tree:
                break
            tree[node.pos] = node
    return list(tree.values())


def route(netlist: Netlist, cells: dict[str, Cell], origins: dict[str, Coord],
          grid: Grid) -> dict[str, list[Node]]:
    """Net name -> all dust nodes of its wire.

    Rip-up and reroute: a net may run over others, which are then removed and
    routed again. Contested positions get more expensive every time.
    """
    pending = deque(name for name, net in netlist.nets.items() if net.sinks)
    limit = ATTEMPTS_PER_NET * len(pending)
    routes: dict[str, list[Node]] = {}
    history: Counter = Counter()

    for attempt in range(limit):
        if not pending:
            return routes
        name = pending.popleft()
        penalty = 10 + attempt / 10
        nodes = route_net(netlist.nets[name], cells, origins, grid, penalty, history)

        victims = set().union(*(node.victims for node in nodes))
        for victim in victims:
            grid.rip_up(victim)
            del routes[victim]
            pending.append(victim)
        for node in nodes:
            if node.victims:
                history[node.pos] += 2

        grid.reserve(name,
                     [n.pos for n in nodes] + [n.repeater for n in nodes if n.repeater],
                     [n.air for n in nodes if n.air])
        routes[name] = nodes

    if pending:
        raise RoutingError(f"Still {len(pending)} nets in conflict after {limit} attempts")
    return routes