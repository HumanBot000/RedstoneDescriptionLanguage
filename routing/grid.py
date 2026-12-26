"""Which positions may carry the dust of which net."""
from typing import Optional

from cells.cell import Cell, Coord
from models.netlist import Netlist
from models.component import PortDirection

MARGIN = 4  # free space around the placement that wires may use
MAX_Y = 8


class Grid:
    def __init__(self, netlist: Netlist, cells: dict[str, Cell], origins: dict[str, Coord]):
        self.blocked: set[Coord] = set()     # cells and their keep-out zones
        self.access: dict[Coord, str] = {}   # position in front of a pin -> net name
        self.wires: dict[Coord, str] = {}    # dust and repeaters -> net name
        self.air: dict[Coord, set[str]] = {}  # must stay empty -> nets relying on it

        for cid, cell in cells.items():
            self._block_cell(cell, origins[cid])

        for name, net in netlist.nets.items():
            for pin in [net.driver, *net.sinks]:
                port = next(p for p in netlist.components[pin.component].ports if p.id == pin.port)
                step = 1 if port.direction == PortDirection.OUTPUT else -1  # south / north
                x, y, z = (o + p for o, p in zip(origins[pin.component], cells[pin.component].pins[pin.port]))
                self.access[(x, y, z + step)] = name
        self.wires.update(self.access)  # keeps other nets away from foreign pins

        xs, _, zs = zip(*self.blocked)
        self.min_x, self.max_x = min(xs) - MARGIN, max(xs) + MARGIN
        self.min_z, self.max_z = min(zs) - MARGIN, max(zs) + MARGIN

    def _block_cell(self, cell: Cell, origin: Coord) -> None:
        """Block the cell's bounding box, one block around it and two above it."""
        (ox, oy, oz), (width, height, length) = origin, cell.size
        for x in range(ox - 1, ox + width + 1):
            for y in range(oy, oy + height + 2):
                for z in range(oz - 1, oz + length + 1):
                    self.blocked.add((x, y, z))

    def in_bounds(self, pos: Coord) -> bool:
        x, y, z = pos
        # y = 0 is reserved for support blocks
        return self.min_x <= x <= self.max_x and 1 <= y <= MAX_Y and self.min_z <= z <= self.max_z

    def conflicts(self, pos: Coord, net: str) -> Optional[set[str]]:
        """Nets that have to be ripped up so `net` can put dust at pos.

        An empty set means the position is free, None means it is never allowed.
        """
        if not self.in_bounds(pos):
            return None
        if pos in self.blocked and self.access.get(pos) != net:
            return None

        x, y, z = pos
        victims = self.air.get(pos, set()) | self.air.get((x, y - 1, z), set())
        # another net's dust must not touch: same or neighbouring column, one level up or down
        for dx, dz in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            for dy in (-1, 0, 1):
                if not self._claim((x + dx, y + dy, z + dz), net, victims):
                    return None
        return victims - {net}

    def air_conflicts(self, air: Coord, net: str) -> Optional[set[str]]:
        """Like conflicts(), for a position that has to stay empty."""
        x, y, z = air
        victims: set[str] = set()
        for pos in (air, (x, y + 1, z)):  # neither dust nor a support block
            if not self._claim(pos, net, victims):
                return None
        return victims

    def _claim(self, pos: Coord, net: str, victims: set[str]) -> bool:
        """Note the owner of pos as a victim; False if it is a foreign pin."""
        owner = self.wires.get(pos, net)
        if owner != net:
            if pos in self.access:
                return False
            victims.add(owner)
        return True

    def reserve(self, net: str, positions: list[Coord], air: list[Coord]) -> None:
        for pos in positions:
            self.wires[pos] = net
        for pos in air:
            self.air.setdefault(pos, set()).add(net)

    def rip_up(self, net: str) -> None:
        """Remove a routed net; its pin positions stay reserved."""
        self.wires = {p: n for p, n in self.wires.items() if n != net or p in self.access}
        for owners in self.air.values():
            owners.discard(net)