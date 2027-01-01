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


class NAND(Component):
    def __init__(self, id: str, inputs: int = 2):
        ports = [
            Port(f"IN{i}", PortDirection.INPUT)
            for i in range(inputs)
        ]

        ports.append(Port("OUT", PortDirection.OUTPUT))

        super().__init__(id=id, ports=ports)

class AND(Component):
    def __init__(self, id: str, inputs: int = 2):
        ports = [
            Port(f"IN{i}", PortDirection.INPUT)
            for i in range(inputs)
        ]

        ports.append(Port("OUT", PortDirection.OUTPUT))

        super().__init__(id=id, ports=ports)

class OR(Component):
    def __init__(self, id: str, inputs: int = 2):
        ports = [
            Port(f"IN{i}", PortDirection.INPUT)
            for i in range(inputs)
        ]

        ports.append(Port("OUT", PortDirection.OUTPUT))

        super().__init__(id=id, ports=ports)

class XOR(Component):
    def __init__(self, id: str, inputs: int = 2):
        ports = [
            Port(f"IN{i}", PortDirection.INPUT)
            for i in range(inputs)
        ]

        ports.append(Port("OUT", PortDirection.OUTPUT))

        super().__init__(id=id, ports=ports)

class Input(Component):
    def __init__(self, id: str):
        super().__init__(id=id, ports=[Port("OUT", PortDirection.OUTPUT)])

class Output(Component):
    def __init__(self, id: str):
        super().__init__(
            id=id,
            ports=[Port("IN", PortDirection.INPUT)]
        )