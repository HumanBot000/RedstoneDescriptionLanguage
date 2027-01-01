from cells.cell import PIN_Y, Cell, Coord, dust, place_on_solid


def output_cell() -> Cell:
    blocks: dict[Coord, str] = {}
    place_on_solid(blocks, 0, 0, dust("north", "south"))
    blocks[(0, PIN_Y, 1)] = "minecraft:redstone_lamp"
    return Cell(
        name="input",
        blocks=blocks,
        pins={"IN": (0, PIN_Y, 0)},
    )