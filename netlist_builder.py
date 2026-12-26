from models.component import NAND, Input
from models.netlist import Net, Netlist, PinRef
from models.node import ASTNode, GateAssign, InputDecl

GATES = {"nand": NAND}


def build_netlist(nodes: list[ASTNode]) -> Netlist:
    netlist = Netlist()

    for node in nodes:
        if isinstance(node, InputDecl):
            component = Input(f"input_{node.name}")
            signal_name = node.name
        elif isinstance(node, GateAssign):
            component = GATES[node.gate](
                f"{node.gate}_{node.target}",
                inputs=len(node.inputs),
            )
            signal_name = node.target
            for input_index, source_name in enumerate(node.inputs):
                netlist.nets[source_name].sinks.append(
                    PinRef(component.id, f"IN{input_index}")
                )
        else:
            raise TypeError(f"Unknown AST node: {node!r}")

        netlist.components[component.id] = component
        netlist.nets[signal_name] = Net(
            signal_name,
            driver=PinRef(component.id, "OUT"),
        )

    return netlist

if __name__ == '__main__':
    print(build_netlist([InputDecl(name='a', line=1), InputDecl(name='b', line=2), GateAssign(target='out', gate='nand', inputs=['a', 'b'], line=3)]))