from dataclasses import dataclass, field

from models.component import Component


@dataclass(frozen=True)
class PinRef:
    component: str
    port: str


@dataclass
class Net:
    name: str
    driver: PinRef
    sinks: list[PinRef] = field(default_factory=list)


@dataclass
class Netlist:
    components: dict[str, Component] = field(default_factory=dict)
    nets: dict[str, Net] = field(default_factory=dict)