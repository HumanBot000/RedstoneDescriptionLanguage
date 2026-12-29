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
    insertion_order = count()
    pending_nodes: list[tuple[float, int, float, Node]] = [
        (float(distance(node.pos, target)), next(insertion_order), 0.0, node)
        for node in tree.values()
    ]
    heapq.heapify(pending_nodes)
    visited_states: dict[Coord, list[tuple[float, int]]] = {}

    # what the tree occupies is fixed for this search, so collect it only once
    tree_occupied = {n.pos for n in tree.values()}
    tree_occupied |= {n.repeater for n in tree.values() if n.repeater}
    tree_airs = {n.air for n in tree.values() if n.air}
    own = {n: (tree_occupied, tree_airs) for n in tree.values()}

    def own_blocks(node: Node) -> tuple[set, set]:
        """The parent's sets plus this node; parents are expanded first."""
        if node not in own:
            assert node.parent is not None
            occupied, airs = own[node.parent]
            added = {node.pos, node.repeater} if node.repeater else {node.pos}
            own[node] = (occupied | added, airs | {node.air} if node.air else airs)
        return own[node]

    while pending_nodes:
        _, _, cost, node = heapq.heappop(pending_nodes)
        # the pin behind the target takes one more step of signal
        if node.pos == target and node.strength > 1:
            return node
        # skip if we were here before, at least as cheap and as strong
        previous_visits = visited_states.setdefault(node.pos, [])
        if any(
            previous_cost <= cost
            and previous_strength >= node.strength
            for previous_cost, previous_strength in previous_visits
        ):
            continue
        previous_visits.append((cost, node.strength))

        for next_node, step_cost in neighbors(node, net, grid, *own_blocks(node)):
            total_cost = (
                cost
                + step_cost
                + penalty * len(next_node.victims)
                + history[next_node.pos]
            )
            if any(c <= total_cost and s >= next_node.strength
                   for c, s in visited_states.get(next_node.pos, ())):
                # Save us heap work of later popping it anyway
                continue
            estimated_total = total_cost + 1.5 * distance(next_node.pos, target)    # near target > cost so far
            heapq.heappush(
                pending_nodes,
                (
                    estimated_total,
                    next(insertion_order),
                    total_cost,
                    next_node,
                ),
            )

    raise RoutingError(f"Net '{net}': no path to {target}")


def pin_access(pin: PinRef, cells: dict[str, Cell], origins: dict[str, Coord], step: int) -> Coord:
    component_origin = origins[pin.component]
    pin_position = cells[pin.component].pins[pin.port]
    pin_x = component_origin[0] + pin_position[0]
    pin_y = component_origin[1] + pin_position[1]
    pin_z = component_origin[2] + pin_position[2]
    return (pin_x, pin_y, pin_z + step)


def route_net(net: Net, cells, origins, grid: Grid, penalty: float,
              history: Counter) -> list[Node]:
    start = pin_access(net.driver, cells, origins, +1)
    tree = {start: Node(start, cells[net.driver.component].output_strength - 1)}

    targets = [pin_access(sink, cells, origins, -1) for sink in net.sinks]
    targets_sorted_by_distance = sorted(
        targets,
        key=lambda target: distance(start, target),
    )
    for target in targets_sorted_by_distance:
        path = find_path(net.name, tree, target, grid, penalty, history)
        for node in path.chain():
            if node.pos in tree:
                break
            tree[node.pos] = node
    return list(tree.values())


def route(netlist: Netlist, cells: dict[str, Cell], origins: dict[str, Coord],
          grid: Grid,
          attempts_per_net: int = ATTEMPTS_PER_NET) -> dict[str, list[Node]]:
    """Net name -> all dust nodes of its wire.

    Rip-up and reroute: a net may run over others, which are then removed and
    routed again. Contested positions get more expensive every time.
    """
    pending = deque(name for name, net in netlist.nets.items() if net.sinks)
    limit = attempts_per_net * len(pending)
    routes: dict[str, list[Node]] = {}
    history: Counter = Counter()

    for attempt in range(limit):
        if not pending:
            return routes
        name = pending.popleft()
        penalty = 10 + attempt / 10
        nodes = route_net(netlist.nets[name], cells, origins, grid, penalty, history)

        victims = set().union(*(node.victims for node in nodes))
        for victim in sorted(victims):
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