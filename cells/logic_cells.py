from cells.cell import PIN_Y, SOLID, Cell, Coord, dust
from cells.nand_cell import MAX_INPUTS, nand_cell


def _check_inputs(gate: str, inputs: int) -> None:
    if not 1 <= inputs <= MAX_INPUTS:
        raise ValueError(f"{gate} supports 1 to {MAX_INPUTS} inputs, got {inputs}")


def and_cell(inputs: int) -> Cell:
    """N-input AND, formed by adding an inverter after the NAND bus."""
    cell = nand_cell(inputs)
    center = inputs - 1
    cell.blocks[(center, PIN_Y, 4)] = SOLID
    cell.blocks[(center, PIN_Y, 5)] = "minecraft:redstone_wall_torch[facing=south]"
    cell.blocks[(center, 0, 6)] = SOLID
    cell.blocks[(center, PIN_Y, 6)] = dust("north", "south")
    cell.pins["OUT"] = (center, PIN_Y, 6)
    cell.name = f"and_{inputs}"
    cell.output_strength = 15
    return cell


def or_cell(inputs: int) -> Cell:
    """N-input OR, using two torch inversions per input before merging."""
    _check_inputs("OR", inputs)
    bus_width = 2 * inputs - 1
    blocks: dict[Coord, str] = {}
    pins: dict[str, Coord] = {}

    for i in range(inputs):
        x = 2 * i
        blocks[(x, 0, 0)] = SOLID
        blocks[(x, PIN_Y, 0)] = dust("north", "south")
        blocks[(x, PIN_Y, 1)] = SOLID
        blocks[(x, PIN_Y, 2)] = "minecraft:redstone_wall_torch[facing=south]"
        blocks[(x, PIN_Y, 3)] = SOLID
        blocks[(x, PIN_Y, 4)] = "minecraft:redstone_wall_torch[facing=south]"
        pins[f"IN{i}"] = (x, PIN_Y, 0)

    for x in range(bus_width):
        sides = []
        if x % 2 == 0:
            sides.append("north")
        if x > 0:
            sides.append("west")
        if x < bus_width - 1:
            sides.append("east")
        blocks[(x, 0, 5)] = SOLID
        blocks[(x, PIN_Y, 5)] = dust(*sides)

    center = inputs - 1
    pins["OUT"] = (center, PIN_Y, 5)
    return Cell(
        name=f"or_{inputs}",
        blocks=blocks,
        pins=pins,
        output_strength=15 - (inputs - 1),
    )


def not_cell() -> Cell:
    """Single-input NOT, which is a one-input NAND."""
    cell = nand_cell(1)
    cell.name = "not"
    return cell
