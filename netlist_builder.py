from models.component import AND, NAND, OR, XOR, Input, Output
from models.netlist import Net, Netlist, PinRef
from models.node import ASTNode, GateAssign, InputDecl

GATES = {"and": AND, "nand": NAND, "or": OR, "xor": XOR}


def build_netlist(nodes: list[ASTNode]) -> Netlist:
    netlist = Netlist()

    for node in nodes:
        if isinstance(node, InputDecl):
            component = Input(f"input_{node.name}")

            netlist.components[component.id] = component
            netlist.nets[node.name] = Net(
                node.name,
                driver=PinRef(component.id, "OUT"),
            )

        elif isinstance(node, GateAssign):
            if node.gate == "out":
                component = Output(f"output_{node.line}")

                netlist.components[component.id] = component

                netlist.nets[node.inputs[0]].sinks.append(
                    PinRef(component.id, "IN")
                )
                continue

            component = GATES[node.gate](
                f"{node.gate}_{node.target}",
                inputs=len(node.inputs),
            )

            netlist.components[component.id] = component
            netlist.nets[node.target] = Net(
                node.target,
                driver=PinRef(component.id, "OUT"),
            )

            for input_index, source_name in enumerate(node.inputs):
                netlist.nets[source_name].sinks.append(
                    PinRef(component.id, f"IN{input_index}")
                )

        else:
            raise TypeError(f"Unknown AST node: {node!r}")

    return netlist

if __name__ == '__main__':
    print(build_netlist([InputDecl(name='a', line=1), InputDecl(name='b', line=2), GateAssign(target='out', gate='nand', inputs=['a', 'b'], line=3)]))