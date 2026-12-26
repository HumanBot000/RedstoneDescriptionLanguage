from models.component import PortDirection
from models.netlist import Netlist, PinRef

def levelize(netlist: Netlist) -> dict[str, int]:
    driven_by = {sink: net.driver.component
                 for net in netlist.nets.values()
                 for sink in net.sinks}
    levels: dict[str, int] = {}

    # components are already in dependency order, thanks to the analyzer
    for cid, component in netlist.components.items():
        levels[cid] = max(
            (levels[driven_by[PinRef(cid, port.id)]] + 1
             for port in component.ports
             if port.direction == PortDirection.INPUT),
            default=0,
        )
    return levels