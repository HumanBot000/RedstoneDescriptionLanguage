"""Physical building block of a component.

Conventions shared by all cells:
  * Signals flow towards +Z (south).
  * Input pins are on the north edge (z = 0), output pins on the south edge.
  * Every pin is redstone dust at y = 1, resting on a support block at y = 0.
"""
from dataclasses import dataclass

Coord = tuple[int, int, int]  # (x, y, z), local to the cell

SOLID = "minecraft:smooth_stone"
PIN_Y = 1


def dust(*sides: str) -> str:
    """Block state of redstone dust connected to the given sides."""
    states = ",".join(f"{side}=side" for side in sides)
    return f"minecraft:redstone_wire[{states}]"


def repeater(facing: str) -> str:
    """Block state of a repeater; `facing` is the side its input is on."""
    return f"minecraft:repeater[facing={facing},delay=1]"


def place_on_solid(blocks: dict[Coord, str], x: int, z: int, block: str) -> None:
    """Put `block` at pin height together with the solid block it rests on."""
    blocks[(x, 0, z)] = SOLID
    blocks[(x, PIN_Y, z)] = block


@dataclass
class Cell:
    name: str
    blocks: dict[Coord, str]
    pins: dict[str, Coord]  # port id -> position
    output_strength: int = 15  # weakest signal the output pin can have

    @property
    def size(self) -> tuple[int, int, int]:
        """(width, height, length); cells start at (0, 0, 0)."""
        return tuple(max(pos[axis] for pos in self.blocks) + 1 for axis in range(3))