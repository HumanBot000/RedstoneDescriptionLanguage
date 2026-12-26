"""Turns a placed and routed circuit into blocks and saves them as .litematic."""
from litemapy import BlockState, Region

from cells.cell import SOLID, Cell, Coord
from routing.moves import Node

DIRECTIONS = {(0, -1): "north", (0, 1): "south", (-1, 0): "west", (1, 0): "east"}
OPPOSITE = {"north": "south", "south": "north", "west": "east", "east": "west"}
WIRE = "minecraft:redstone_wire"


def direction(a: Coord, b: Coord) -> str:
    """Compass direction from a to the neighbouring column b."""
    return DIRECTIONS[(b[0] - a[0], b[2] - a[2])]


def parse_block(text: str) -> tuple[str, dict[str, str]]:
    block_id, _, states = text.rstrip("]").partition("[")
    return block_id, dict(pair.split("=") for pair in states.split(",") if pair)


def build_blocks(netlist, cells: dict[str, Cell], origins: dict[str, Coord],
                 routes: dict[str, list[Node]]) -> dict[Coord, str]:
    blocks: dict[Coord, str] = {}
    dust: dict[Coord, dict[str, str]] = {}  # position -> side -> "side" | "up"

    def world(cid: str, local: Coord) -> Coord:
        return tuple(o + p for o, p in zip(origins[cid], local))

    for cid, cell in cells.items():
        for local, text in cell.blocks.items():
            block_id, states = parse_block(text)
            if block_id == WIRE:
                dust[world(cid, local)] = states
            else:
                blocks[world(cid, local)] = text

    def connect(a: Coord, b: Coord) -> None:
        """Connect two neighbouring pieces of dust (or dust and repeater)."""
        for here, there in ((a, b), (b, a)):
            if here in dust:
                dust[here][direction(here, there)] = "up" if there[1] > here[1] else "side"

    for name, nodes in routes.items():
        for node in nodes:
            dust.setdefault(node.pos, {})
            blocks[(node.pos[0], node.pos[1] - 1, node.pos[2])] = SOLID

        for node in nodes:
            if node.repeater:
                x, y, z = node.repeater
                facing = direction(node.pos, node.repeater)  # points to the input side
                blocks[(x, y, z)] = f"minecraft:repeater[facing={facing},delay=1]"
                blocks[(x, y - 1, z)] = SOLID
                connect(node.parent.pos, node.repeater)
                connect(node.repeater, node.pos)
            elif node.parent:
                connect(node.parent.pos, node.pos)

        # hook the wire up to the pins: outputs lie north of it, inputs south
        net = netlist.nets[name]
        for pin, step in [(net.driver, 1), *((sink, -1) for sink in net.sinks)]:
            x, y, z = world(pin.component, cells[pin.component].pins[pin.port])
            connect((x, y, z), (x, y, z + step))

    for pos, sides in dust.items():
        # in game, dust with a single connection always runs straight through
        if len(sides) == 1:
            sides.setdefault(OPPOSITE[next(iter(sides))], "side")
        states = ",".join(f"{side}={sides.get(side, 'none')}" for side in OPPOSITE)
        blocks[pos] = f"{WIRE}[{states}]"
    return blocks


def export_litematic(blocks: dict[Coord, str], filename: str, name: str = "rdl_circuit") -> None:
    low = [min(pos[axis] for pos in blocks) for axis in range(3)]
    size = [max(pos[axis] for pos in blocks) - low[axis] + 1 for axis in range(3)]

    region = Region(0, 0, 0, *size)
    for pos, text in blocks.items():
        block_id, states = parse_block(text)
        region[tuple(p - l for p, l in zip(pos, low))] = BlockState(block_id, **states)

    region.as_schematic(name=name, author="RDL Compiler",
                        description="Generated from Redstone Description Language").save(filename)