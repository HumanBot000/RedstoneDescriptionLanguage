from dataclasses import dataclass
from typing import List, Union


@dataclass
class InputDecl:
    name: str
    line: int


@dataclass
class GateAssign:
    target: str | None
    gate: str
    inputs: List[str]
    line: int


ASTNode = Union[InputDecl, GateAssign]
