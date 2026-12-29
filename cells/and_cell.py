from cells.bus import merge_bus
from cells.cell import PIN_Y, SOLID, Cell, Coord, dust

# The farthest torch is (inputs - 1) blocks from the middle of the bus, and one
# more dust leads into the output inverter. With 15 inputs that dust would be dead.
MAX_INPUTS = 14


def and_cell(inputs: int = 2) -> Cell:
    """N-input AND: one inverter per input, a dust bus, one output inverter.

    AND(a, b) = NOT(NOT a OR NOT b)

    Side view through the middle of the cell (signal flows left to right):
        y=1   dust   block   torch   bus   dust   block   torch   dust
        y=0   block    -       -    block  block    -       -    block
        z       0      1       2      3      4      5       6      7
    """
    if not 1 <= inputs <= MAX_INPUTS:
        raise ValueError(f"AND supports 1 to {MAX_INPUTS} inputs, got {inputs}")

    blocks: dict[Coord, str] = {}
    pins: dict[str, Coord] = {}

    for i in range(inputs):
        x = 2 * i
        blocks[(x, 0, 0)] = SOLID
        blocks[(x, PIN_Y, 0)] = dust("north", "south")
        blocks[(x, PIN_Y, 1)] = SOLID
        blocks[(x, PIN_Y, 2)] = "minecraft:redstone_wall_torch[facing=south]"
        pins[f"IN{i}"] = (x, PIN_Y, 0)

    mid, _, _ = merge_bus(blocks, inputs, z=3, south=True)

    blocks[(mid, 0, 4)] = SOLID
    blocks[(mid, PIN_Y, 4)] = dust("north", "south")  # points into the block, so powers it
    blocks[(mid, PIN_Y, 5)] = SOLID
    blocks[(mid, PIN_Y, 6)] = "minecraft:redstone_wall_torch[facing=south]"
    blocks[(mid, 0, 7)] = SOLID
    blocks[(mid, PIN_Y, 7)] = dust("north", "south")
    pins["OUT"] = (mid, PIN_Y, 7)

    # output_strength stays 15: the output is refreshed by its own torch
    return Cell(name=f"and_{inputs}", blocks=blocks, pins=pins)
