from dataclasses import dataclass, field
from enum import Enum


class PortDirection(Enum):
    INPUT = "input"
    OUTPUT = "output"


@dataclass
class Port:
    id: str
    direction: PortDirection


@dataclass
class Component:
    id: str
    ports: list[Port] = field(default_factory=list)


class VariableInputGate(Component):
    def __init__(self, id: str, inputs: int = 2):
        if not 1 <= inputs <= 15:
            raise ValueError(
                f"{type(self).__name__} supports 1 to 15 inputs, got {inputs}"
            )
        ports = [
            Port(f"IN{i}", PortDirection.INPUT)
            for i in range(inputs)
        ]
        ports.append(Port("OUT", PortDirection.OUTPUT))
        super().__init__(id=id, ports=ports)


class NAND(VariableInputGate):
    pass


class AND(VariableInputGate):
    pass


class OR(VariableInputGate):
    pass


class NOT(Component):
    def __init__(self, id: str, inputs: int = 1):
        if inputs != 1:
            raise ValueError(f"NOT supports exactly 1 input, got {inputs}")
        super().__init__(
            id=id,
            ports=[
                Port("IN0", PortDirection.INPUT),
                Port("OUT", PortDirection.OUTPUT),
            ],
        )


class Input(Component):
    def __init__(self, id: str):
        super().__init__(id=id, ports=[Port("OUT", PortDirection.OUTPUT)])

class Output(Component):
    def __init__(self, id: str):
        super().__init__(
            id=id,
            ports=[Port("IN", PortDirection.INPUT)]
        )