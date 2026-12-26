"""Turns a placed and routed circuit into blocks and saves them as .litematic."""
from litemapy import BlockState, Region

from cells.cell import SOLID, Cell, Coord
from routing.moves import Node

DIRECTIONS = {(0, -1): "north", (0, 1): "south", (-1, 0): "west", (1, 0): "east"}
OPPOSITE = {"north": "south", "south": "north", "west": "east", "east": "west"}
WIRE = "minecraft:redstone_wire"


def direction(start: Coord, end: Coord) -> str:
    """Compass direction from start to the neighbouring column end."""
    horizontal_offset = (
        end[0] - start[0],
        end[2] - start[2],
    )
    return DIRECTIONS[horizontal_offset]


def parse_block(text: str) -> tuple[str, dict[str, str]]:
    block_id, separator, state_text = text.rstrip("]").partition("[")
    if not separator:
        return block_id, {}

    block_states = {}
    for state_assignment in state_text.split(","):
        if state_assignment:
            state_name, state_value = state_assignment.split("=")
            block_states[state_name] = state_value
    return block_id, block_states


def build_blocks(netlist, cells: dict[str, Cell], origins: dict[str, Coord],
                 routes: dict[str, list[Node]]) -> dict[Coord, str]:
    blocks: dict[Coord, str] = {}
    dust_connections: dict[Coord, dict[str, str]] = {}

    def world_position(component_id: str, local_position: Coord) -> Coord:
        component_origin = origins[component_id]
        return (
            component_origin[0] + local_position[0],
            component_origin[1] + local_position[1],
            component_origin[2] + local_position[2],
        )

    for component_id, cell in cells.items():
        for local_position, block_text in cell.blocks.items():
            block_id, states = parse_block(block_text)
            if block_id == WIRE:
                dust_connections[
                    world_position(component_id, local_position)
                ] = states
            else:
                blocks[
                    world_position(component_id, local_position)
                ] = block_text

    def connect_dust(first: Coord, second: Coord) -> None:
        """Connect two neighbouring pieces of dust (or dust and repeater)."""
        for from_position, to_position in (
            (first, second),
            (second, first),
        ):
            if from_position in dust_connections:
                connection_direction = direction(
                    from_position,
                    to_position,
                )
                connection_state = (
                    "up"
                    if to_position[1] > from_position[1]
                    else "side"
                )
                dust_connections[from_position][
                    connection_direction
                ] = connection_state

    for net_name, nodes in routes.items():
        for node in nodes:
            dust_connections.setdefault(node.pos, {})
            support_position = (
                node.pos[0],
                node.pos[1] - 1,
                node.pos[2],
            )
            blocks[support_position] = SOLID

        for node in nodes:
            if node.repeater:
                repeater_x, repeater_y, repeater_z = node.repeater
                repeater_facing = direction(
                    node.pos,
                    node.repeater,
                )
                blocks[
                    (repeater_x, repeater_y, repeater_z)
                ] = (
                    "minecraft:repeater"
                    f"[facing={repeater_facing},delay=1]"
                )
                blocks[
                    (repeater_x, repeater_y - 1, repeater_z)
                ] = SOLID
                connect_dust(node.parent.pos, node.repeater)
                connect_dust(node.repeater, node.pos)
            elif node.parent:
                connect_dust(node.parent.pos, node.pos)

        # hook the wire up to the pins: outputs lie north of it, inputs south
        net = netlist.nets[net_name]
        pin_connections = [
            (net.driver, 1),
            *((sink, -1) for sink in net.sinks),
        ]
        for pin, z_step in pin_connections:
            pin_x, pin_y, pin_z = world_position(
                pin.component,
                cells[pin.component].pins[pin.port],
            )
            connect_dust(
                (pin_x, pin_y, pin_z),
                (pin_x, pin_y, pin_z + z_step),
            )

    for position, sides in dust_connections.items():
        # in game, dust with a single connection always runs straight through
        if len(sides) == 1:
            only_connection = next(iter(sides))
            opposite_connection = OPPOSITE[only_connection]
            sides.setdefault(opposite_connection, "side")
        state_text = ",".join(
            f"{side}={sides.get(side, 'none')}"
            for side in OPPOSITE
        )
        blocks[position] = f"{WIRE}[{state_text}]"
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