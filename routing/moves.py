"""All redstone rules for extending a wire live here."""
from dataclasses import dataclass
from typing import Iterator, Optional

from cells.cell import Coord
from routing.grid import Grid

SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
DUST_COST, CLIMB_COST, REPEATER_COST = 1.0, 1.5, 3.0


NEAR = tuple((dx, dy, dz) for dx, dz in ((0, 0), *SIDES) for dy in (-1, 0, 1))


@dataclass(frozen=True, eq=False)
class Node:
    """One dust position. `repeater` is set if a repeater feeds this dust."""
    pos: Coord
    strength: int
    parent: Optional["Node"] = None
    repeater: Optional[Coord] = None
    air: Optional[Coord] = None  # position the step into this node needs empty
    victims: frozenset = frozenset()  # nets this step collides with

    def chain(self) -> Iterator["Node"]:
        node: Optional["Node"] = self
        while node:
            yield node
            node = node.parent


NO_VICTIMS: frozenset = frozenset()


def touches_any(pos: Coord, occupied: set, allowed: Optional[Coord]) -> bool:
    """Is there dust or a repeater (other than `allowed`) next to pos?"""
    x, y, z = pos
    for dx, dy, dz in NEAR:
        near = (x + dx, y + dy, z + dz)
        if near in occupied and near != allowed:
            return True
    return False


def fits_path(start: Coord, new: list[Coord], air: Optional[Coord],
              occupied: set, airs: set) -> bool:
    """A wire must not short or cut itself or the rest of its own net."""
    for i, pos in enumerate(new):
        # only the first new block may touch the dust it grows from
        if touches_any(pos, occupied, start if i == 0 else None):
            return False
        x, y, z = pos
        if pos in airs or (x, y - 1, z) in airs:
            return False
    if air:
        x, y, z = air
        if air in occupied or (x, y + 1, z) in occupied:
            return False
    return True


def neighbors(node: Node, net: str, grid: Grid, occupied: set,
              airs: set) -> Iterator[tuple[Node, float]]:
    """All legal ways to extend the wire from `node`, with their base cost.

    `occupied` and `airs` describe the net's own tree and the path up to `node`.
    """
    x, y, z = node.pos
    for dx, dz in SIDES:
        # dust: flat, one up, one down
        if node.strength > 1:
            for dy in (0, 1, -1):
                pos = (x + dx, y + dy, z + dz)
                air = None
                if dy == 1:
                    air = (x, y + 1, z)            # above the lower (old) dust
                elif dy == -1:
                    air = (x + dx, y, z + dz)      # above the lower (new) dust
                victims = grid.conflicts(pos, net)
                if victims is None or not fits_path(node.pos, [pos], air, occupied, airs):
                    continue
                air_victims = grid.air_conflicts(air, net) if air else NO_VICTIMS
                if air_victims is None:
                    continue
                cost = DUST_COST if dy == 0 else CLIMB_COST
                yield Node(pos, node.strength - 1, node, air=air,
                           victims=frozenset(victims | air_victims) if victims or air_victims else NO_VICTIMS), cost

        # repeater: straight and flat, two blocks
        repeater = (x + dx, y, z + dz)
        output = (x + 2 * dx, y, z + 2 * dz)
        if repeater in grid.access:
            continue
        first = grid.conflicts(repeater, net)
        if first is None:
            continue
        second = grid.conflicts(output, net)
        if second is not None and fits_path(node.pos, [repeater, output], None, occupied, airs):
            yield Node(output, 15, node, repeater=repeater,
                       victims=frozenset(first | second) if first or second else NO_VICTIMS), REPEATER_COST