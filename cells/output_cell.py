from cells.cell import PIN_Y, SOLID, Cell, dust


def output_cell() -> Cell:
    return Cell(
        name="input",
        blocks={
            (0, 0, 0): SOLID,
            (0, PIN_Y, 0): dust("north", "south"),
            (0, PIN_Y, 1): "minecraft:redstone_lamp",
        },
        pins={"IN": (0, PIN_Y, 0)},
    )