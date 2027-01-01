"""Incremental channel shrinking.

Instead of routing every smaller layout from scratch, remove one empty row from
a working layout, keep the wires that are still legal and reroute the others.
"""
from collections import Counter, deque

from placement.levelize import levelize
from placement.placer import place
from routing.grid import Grid
from routing.moves import Node
from routing.router import RoutingError, route_net

# Reroute attempts per net of the circuit before a removed row counts as too much.
ATTEMPTS_PER_NET = 2
ROWS_PER_STEP = 3  # rows of a gap to try removing before giving up on it


def shift(pos, cut: int):
    """Where pos ends up once row `cut` is removed."""
    if pos is None:
        return None
    x, y, z = pos
    return (x, y, z - 1 if z > cut else z)


def uses_row(nodes: list[Node], row: int) -> bool:
    return any(pos and pos[2] == row
               for node in nodes for pos in (node.pos, node.repeater, node.air))


def move_wire(nodes: list[Node], cut: int) -> list[Node]:
    moved: dict = {}
    by_pos = {node.pos: node for node in nodes}

    def build(node: Node) -> Node:
        # a parent may be a different object at the same position
        if node.pos not in moved:
            parent = build(by_pos[node.parent.pos]) if node.parent else None
            moved[node.pos] = Node(shift(node.pos, cut), node.strength, parent,
                                   shift(node.repeater, cut), shift(node.air, cut))
        return moved[node.pos]

    return [build(node) for node in nodes]


def reserve(grid: Grid, name: str, nodes: list[Node]) -> None:
    grid.reserve(name,
                 [n.pos for n in nodes] + [n.repeater for n in nodes if n.repeater],
                 [n.air for n in nodes if n.air])


def still_legal(grid: Grid, name: str, nodes: list[Node]) -> bool:
    return (all(grid.conflicts(pos, name) == set()
                for node in nodes for pos in (node.pos, node.repeater) if pos)
            and all(grid.air_conflicts(node.air, name) == set()
                    for node in nodes if node.air))


def remove_row(netlist, cells, spacing: int, channels: list[int], cut: int, routes):
    """Layout for the smaller `channels`, reusing `routes` of the larger one."""
    origins = place(netlist, cells, spacing=spacing, channels=channels)
    grid = Grid(netlist, cells, origins)
    kept: dict[str, list[Node]] = {}
    pending: deque = deque()
    for name, nodes in routes.items():
        if not uses_row(nodes, cut):
            moved = move_wire(nodes, cut)
            if still_legal(grid, name, moved):
                reserve(grid, name, moved)
                kept[name] = moved
                continue
        pending.append(name)

    history: Counter = Counter()
    for attempt in range(ATTEMPTS_PER_NET * len(routes)):
        if not pending:
            break
        name = pending.popleft()
        nodes = route_net(netlist.nets[name], cells, origins, grid, 10 + attempt / 10, history)
        for victim in sorted(set().union(*(node.victims for node in nodes))):
            grid.rip_up(victim)
            del kept[victim]
            pending.append(victim)
        for node in nodes:
            if node.victims:
                history[node.pos] += 2
        reserve(grid, name, nodes)
        kept[name] = nodes
    if pending:
        raise RoutingError(f"Still {len(pending)} nets in conflict")
    return origins, kept


def shrink_channels(netlist, cells, spacing: int, channels: list[int], layout,
                    min_channel: int):
    """Remove rows from one gap at a time for as long as it still routes."""
    levels = levelize(netlist)
    for gap in range(len(channels)):
        while channels[gap] > min_channel:
            origins, routes = layout
            end = min(origins[cid][2] for cid, level in levels.items() if level == gap + 1)
            # rows with few wires are the cheapest to remove
            rows = sorted(range(end - channels[gap], end),
                          key=lambda row: sum(uses_row(w, row) for w in routes.values()))
            candidate = [*channels[:gap], channels[gap] - 1, *channels[gap + 1:]]
            print(f"Trying channels={candidate}", flush=True)
            for cut in rows[:ROWS_PER_STEP]:
                try:
                    layout = remove_row(netlist, cells, spacing, candidate, cut, routes)
                    channels = candidate
                    break
                except RoutingError:
                    continue
            else:
                break
    return channels, layout
