from models.component import NAND, Input
from models.netlist import Net, Netlist, PinRef
from models.node import ASTNode, GateAssign, InputDecl

GATES = {"nand": NAND}


def build_netlist(nodes: list[ASTNode]) -> Netlist:
    netlist = Netlist()

    for node in nodes:
        if isinstance(node, InputDecl):
            component = Input(f"input_{node.name}")
            signal = node.name
        elif isinstance(node, GateAssign):
            component = GATES[node.gate](f"{node.gate}_{node.target}", inputs=len(node.inputs))
            signal = node.target
            for i, source in enumerate(node.inputs):
                netlist.nets[source].sinks.append(PinRef(component.id, f"IN{i}"))
        else:
            raise TypeError(f"Unknown AST node: {node!r}")

        netlist.components[component.id] = component
        netlist.nets[signal] = Net(signal, driver=PinRef(component.id, "OUT"))

    return netlist

if __name__ == '__main__':
    print(build_netlist([InputDecl(name='a', line=1), InputDecl(name='b', line=2), GateAssign(target='out', gate='nand', inputs=['a', 'b'], line=3)]))