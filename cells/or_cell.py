from cells.bus import merge_bus
from cells.cell import PIN_Y, SOLID, Cell, Coord, dust

# With 15 inputs the output pin would only carry strength 1, so the router's
# first dust behind it would be dead.
MAX_INPUTS = 14


def or_cell(inputs: int = 2) -> Cell:
    """N-input OR: one repeater per input, outputs merged on a dust bus.

    The repeaters act as diodes. Without them a powered input would feed back
    into the nets of all other inputs.

    Side view of one input column (signal flows left to right):
        y=1   dust   repeater   bus dust
        y=0   block  block      block
        z       0       1          2
    """
    if not 1 <= inputs <= MAX_INPUTS:
        raise ValueError(f"OR supports 1 to {MAX_INPUTS} inputs, got {inputs}")

    blocks: dict[Coord, str] = {}
    pins: dict[str, Coord] = {}

    for i in range(inputs):
        x = 2 * i
        blocks[(x, 0, 0)] = SOLID
        blocks[(x, PIN_Y, 0)] = dust("north", "south")
        blocks[(x, 0, 1)] = SOLID
        # a repeater "faces" its input side
        blocks[(x, PIN_Y, 1)] = "minecraft:repeater[facing=north,delay=1]"
        pins[f"IN{i}"] = (x, PIN_Y, 0)

    pins["OUT"] = merge_bus(blocks, inputs, z=2)

    return Cell(name=f"or_{inputs}", blocks=blocks, pins=pins,
                output_strength=15 - (inputs - 1))
