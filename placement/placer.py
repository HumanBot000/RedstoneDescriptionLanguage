"""Row placement: one row per logic level, rows advance towards +Z."""
from cells.cell import Cell, Coord
from models.netlist import Netlist
from placement.levelize import levelize

CELL_SPACING = 2    # empty columns between neighboring cells
CHANNEL_LENGTH = 6  # empty rows between levels, reserved for routing


def place(netlist: Netlist, cells: dict[str, Cell],
          spacing: int = CELL_SPACING,
          channel: int = CHANNEL_LENGTH) -> dict[str, Coord]:
    """Component id -> origin of its cell in world coordinates."""
    levels = levelize(netlist)
    rows: list[list[str]] = [[] for _ in range(max(levels.values(), default=-1) + 1)]
    for cid, level in levels.items():
        rows[level].append(cid)

    # sink -> drivers
    drivers: dict[str, list] = {}
    for net in netlist.nets.values():
        for sink in net.sinks:
            drivers.setdefault(sink.component, []).append(net.driver)

    origins: dict[str, Coord] = {}
    z = 0

    def pin_x(pin) -> int:
        return origins[pin.component][0] + cells[pin.component].pins[pin.port][0] # global cords

    def ideal_x(cid: str) -> int:
        """Origin that centres the cell below its drivers."""
        if cid not in drivers:
            return 0
        xs = [pin_x(pin) for pin in drivers[cid]]
        width = cells[cid].size[0]
        return round(sum(xs) / len(xs) - (width - 1) / 2)

    for row in rows:
        next_free_x = 0
        # ordering by ideal position avoids most wire crossings
        for cid in sorted(row, key=ideal_x):
            x = max(next_free_x, ideal_x(cid))
            origins[cid] = (x, 0, z)
            next_free_x = x + cells[cid].size[0] + spacing
        z += max(cells[cid].size[2] for cid in row) + channel

    return origins