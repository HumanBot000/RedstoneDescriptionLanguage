from models.component import PortDirection
from models.netlist import Netlist, PinRef

def levelize(netlist: Netlist) -> dict[str, int]:
    driver_for_sink = {
        sink: net.driver.component
        for net in netlist.nets.values()
        for sink in net.sinks
    }
    component_levels: dict[str, int] = {}

    # components are already in dependency order, thanks to the analyzer
    for cid, component in netlist.components.items():
        component_levels[cid] = max(
            (
                component_levels[driver_for_sink[PinRef(cid, port.id)]] + 1
                for port in component.ports
                if port.direction == PortDirection.INPUT
            ),
            default=0,
        )
    return component_levels