from models.component import AND, NAND, NOT, OR, Input, Output
from models.netlist import Net, Netlist, PinRef
from models.node import ASTNode, GateAssign, InputDecl

GATES = {
    "nand": NAND,
    "and": AND,
    "or": OR,
    "not": NOT,
}


def _add_nand(netlist: Netlist, input_names: list[str], target: str) -> None:
    component = NAND(f"nand_{target}", inputs=len(input_names))
    netlist.components[component.id] = component
    netlist.nets[target] = Net(
        target,
        driver=PinRef(component.id, "OUT"),
    )
    for input_index, source_name in enumerate(input_names):
        netlist.nets[source_name].sinks.append(
            PinRef(component.id, f"IN{input_index}")
        )


def build_netlist(nodes: list[ASTNode]) -> Netlist:
    netlist = Netlist()
    internal_id = 0
    reserved_names = {
        node.name if isinstance(node, InputDecl) else node.target
        for node in nodes
        if isinstance(node, (InputDecl, GateAssign))
    }

    def next_internal_name() -> str:
        nonlocal internal_id
        while True:
            name = f"__rdl_internal_xor_{internal_id}"
            internal_id += 1
            if name not in reserved_names and name not in netlist.nets:
                reserved_names.add(name)
                return name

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

            if node.gate == "xor":
                if len(node.inputs) == 1:
                    netlist.nets[node.target] = Net(
                        node.target,
                        driver=netlist.nets[node.inputs[0]].driver,
                    )
                    continue

                result = node.inputs[0]
                for index, source_name in enumerate(node.inputs[1:]):
                    is_last = index == len(node.inputs) - 2
                    output_name = node.target if is_last else next_internal_name()
                    nand_ab = next_internal_name()
                    nand_a_intermediate = next_internal_name()
                    nand_b_intermediate = next_internal_name()
                    _add_nand(netlist, [result, source_name], nand_ab)
                    _add_nand(netlist, [result, nand_ab], nand_a_intermediate)
                    _add_nand(netlist, [source_name, nand_ab], nand_b_intermediate)
                    _add_nand(
                        netlist,
                        [nand_a_intermediate, nand_b_intermediate],
                        output_name,
                    )
                    result = output_name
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