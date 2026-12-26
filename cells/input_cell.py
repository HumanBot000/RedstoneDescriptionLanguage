from cells.cell import PIN_Y, SOLID, Cell, dust


def input_cell() -> Cell:
    return Cell(
        name="input",
        blocks={
            (0, 0, 0): SOLID,
            (0, PIN_Y, 0): dust("north", "south"),
        },
        pins={"OUT": (0, PIN_Y, 0)},
    )