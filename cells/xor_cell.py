from cells.cell import PIN_Y, Cell, Coord, dust, place_on_solid, repeater

INPUTS = 2


def xor_cell(inputs: int = INPUTS) -> Cell:
    """XOR from two comparators in subtract mode: (A|B) - A merged with (A|B) - B.
    """
    if inputs != INPUTS:
        raise ValueError(f"XOR supports {INPUTS} inputs, got {inputs}")

    blocks: dict[Coord, str] = {}

    comparator = "minecraft:comparator[facing=north,mode=subtract]"

    for x, corner, towards_middle in ((0, "east", "west"), (5, "west", "east")):
        place_on_solid(blocks, x, 0, dust("north", "south"))
        place_on_solid(blocks, x, 1, repeater("north"))
        place_on_solid(blocks, x, 2, dust("north", "south", corner))
        place_on_solid(blocks, x, 3, dust("north", corner))
        inner = 1 if x == 0 else 4
        place_on_solid(blocks, inner, 2, repeater(towards_middle))  # isolates A from B
        place_on_solid(blocks, inner, 3, repeater(towards_middle))  # side input, strength 15

    place_on_solid(blocks, 2, 2, dust("west", "east", "south"))
    place_on_solid(blocks, 3, 2, dust("west", "east", "south"))
    place_on_solid(blocks, 2, 3, comparator)
    place_on_solid(blocks, 3, 3, comparator)
    place_on_solid(blocks, 2, 4, dust("north", "east"))
    place_on_solid(blocks, 3, 4, dust("north", "west"))

    pins = {"IN0": (0, PIN_Y, 0), "IN1": (5, PIN_Y, 0), "OUT": (2, PIN_Y, 4)}
    return Cell(name="xor_2", blocks=blocks, pins=pins, output_strength=13)
