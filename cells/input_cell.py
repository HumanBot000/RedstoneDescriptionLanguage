from cells.cell import PIN_Y, Cell, Coord, dust, place_on_solid


def input_cell() -> Cell:
    blocks: dict[Coord, str] = {}
    place_on_solid(blocks, 0, 0, dust("north", "south"))
    return Cell(
        name="input",
        blocks=blocks,
        pins={"OUT": (0, PIN_Y, 0)},
    )