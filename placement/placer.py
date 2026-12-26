"""Row placement: one row per logic level, rows advance towards +Z."""
from cells.cell import Cell, Coord
from models.netlist import Netlist
from placement.levelize import levelize

CELL_SPACING = 2    # empty columns between neighboring cells
CHANNEL_LENGTH = 4  # empty rows between levels, reserved for routing


def place(netlist: Netlist, cells: dict[str, Cell],
          spacing: int = CELL_SPACING,
          channels: list[int] | None = None) -> dict[str, Coord]:
    """Component id -> origin of its cell in world coordinates.

    channels[i] is the number of empty rows between level i and level i + 1.
    """
    component_levels = levelize(netlist)
    rows: list[list[str]] = [
        []
        for _ in range(max(component_levels.values(), default=-1) + 1)
    ]
    for component_id, level in component_levels.items():
        rows[level].append(component_id)

    # Component id -> driver pin references feeding that component.
    drivers_by_component: dict[str, list] = {}
    for net in netlist.nets.values():
        for sink in net.sinks:
            drivers_by_component.setdefault(sink.component, []).append(net.driver)

    if channels is None:
        channels = [CHANNEL_LENGTH] * max(len(rows) - 1, 0)

    origins: dict[str, Coord] = {}
    row_z = 0

    def pin_world_x(pin) -> int:
        component_origin = origins[pin.component]
        pin_origin = cells[pin.component].pins[pin.port]
        return component_origin[0] + pin_origin[0]

    def ideal_component_x(component_id: str) -> int:
        """Origin that centres the cell below its drivers."""
        if component_id not in drivers_by_component:
            return 0
        driver_positions = [
            pin_world_x(pin)
            for pin in drivers_by_component[component_id]
        ]
        cell_width = cells[component_id].size[0]
        average_driver_x = sum(driver_positions) / len(driver_positions)
        return round(average_driver_x - (cell_width - 1) / 2)

    for level, row in enumerate(rows):
        next_free_x = 0
        # Ordering by the ideal position reduces crossings between nearby nets.
        for component_id in sorted(row, key=ideal_component_x):
            component_x = max(
                next_free_x,
                ideal_component_x(component_id),
            )
            origins[component_id] = (component_x, 0, row_z)
            next_free_x = (
                component_x
                + cells[component_id].size[0]
                + spacing
            )

        if row:
            longest_row_cell = max(
                cells[component_id].size[2]
                for component_id in row
            )
            gap = channels[level] if level < len(channels) else 0
            row_z += longest_row_cell + gap

    return origins