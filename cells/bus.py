"""Dust bus that merges several signal columns into one output pin."""
from cells.cell import PIN_Y, SOLID, Coord, dust


def merge_bus(blocks: dict[Coord, str], inputs: int, z: int, south: bool = False) -> Coord:
    """Add a bus in row z, fed from the north at every even x.

    With `south`, the middle dust also connects to the south.
    Returns the position of the output pin in the middle of the bus.
    """
    bus_width = 2 * inputs - 1  # one empty column between inputs
    for x in range(bus_width):
        sides = []
        if x % 2 == 0:
            sides.append("north")  # towards the feeding block
        if x > 0:
            sides.append("west")
        if x < bus_width - 1:
            sides.append("east")
        if south and x == inputs - 1:
            sides.append("south")
        blocks[(x, 0, z)] = SOLID
        blocks[(x, PIN_Y, z)] = dust(*sides)
    return (inputs - 1, PIN_Y, z)
