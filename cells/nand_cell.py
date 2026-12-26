from cells.cell import PIN_Y, SOLID, Cell, Coord, dust

# The output pin sits in the middle of the bus, at most (inputs - 1) blocks
# away from the farthest torch. Dust carries a signal 14 blocks further.
MAX_INPUTS = 15


def nand_cell(inputs: int = 2) -> Cell:
    """N-input NAND: one inverter per input, outputs merged on a dust bus.

    Side view of one input column (signal flows left to right):
        y=1   dust   block   wall torch   bus dust
        y=0   block    -         -        block
        z       0      1         2           3
    """
    if not 1 <= inputs <= MAX_INPUTS:
        raise ValueError(f"NAND supports 1 to {MAX_INPUTS} inputs, got {inputs}")

    bus_width = 2 * inputs - 1  # one empty column between inputs
    blocks: dict[Coord, str] = {}
    pins: dict[str, Coord] = {}

    for i in range(inputs):
        x = 2 * i
        blocks[(x, 0, 0)] = SOLID
        blocks[(x, PIN_Y, 0)] = dust("north", "south")
        blocks[(x, PIN_Y, 1)] = SOLID
        blocks[(x, PIN_Y, 2)] = "minecraft:redstone_wall_torch[facing=south]"
        pins[f"IN{i}"] = (x, PIN_Y, 0)

    for x in range(bus_width):
        sides = []
        if x % 2 == 0:
            sides.append("north")  # towards the torch
        if x > 0:
            sides.append("west")
        if x < bus_width - 1:
            sides.append("east")
        blocks[(x, 0, 3)] = SOLID
        blocks[(x, PIN_Y, 3)] = dust(*sides)

    pins["OUT"] = (inputs - 1, PIN_Y, 3)

    return Cell(name=f"nand_{inputs}", blocks=blocks, pins=pins,
                output_strength=15 - (inputs - 1))