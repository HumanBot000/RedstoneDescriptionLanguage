from cells.cell import Cell
from cells.input_cell import input_cell
from cells.logic_cells import and_cell, not_cell, or_cell
from cells.nand_cell import nand_cell
from cells.output_cell import output_cell
from models.component import AND, NAND, NOT, OR, Component, Input, PortDirection, Output
from models.netlist import Netlist


def input_count(component: Component) -> int:
    return sum(port.direction == PortDirection.INPUT for port in component.ports)


CELL_BUILDERS = {
    Input: lambda component: input_cell(),
    NAND: lambda component: nand_cell(input_count(component)),
    AND: lambda component: and_cell(input_count(component)),
    OR: lambda component: or_cell(input_count(component)),
    NOT: lambda component: not_cell(),
    Output: lambda component: output_cell()
}


def map_to_cell(component: Component) -> Cell:
    cell = CELL_BUILDERS[type(component)](component)
    ports = {port.id for port in component.ports}
    if set(cell.pins) != ports:
        raise ValueError(f"{component.id}: cell pins {set(cell.pins)} != ports {ports}")
    return cell


def map_netlist(netlist: Netlist) -> dict[str, Cell]:
    """Component id -> cell."""
    return {cid: map_to_cell(component) for cid, component in netlist.components.items()}