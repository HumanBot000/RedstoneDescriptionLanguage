from dataclasses import dataclass
from string import ascii_lowercase
from typing import Dict, Tuple
from litemapy import BlockState, Region

Coord = Tuple[int, int, int]  # (x, y, z)


@dataclass
class Cell:
    name: str
    blocks: Dict[Coord, str]   # Local (dx, dy, dz) -> "minecraft:..."
    inputs: Dict[str, Coord]   # Pin name -> Local (dx, dy, dz)
    outputs: Dict[str, Coord]  # Pin name -> Local (dx, dy, dz)

    @property
    def size(self) -> Tuple[int, int, int]:
        xs = [c[0] for c in self.blocks]
        ys = [c[1] for c in self.blocks]
        zs = [c[2] for c in self.blocks]
        return (max(xs) + 1, max(ys) + 1, max(zs) + 1)


def parse_block_state(block_str: str) -> BlockState:
    """Parses 'minecraft:lever[face=floor,facing=south]' into BlockState('minecraft:lever', face='floor', facing='south')."""
    if "[" not in block_str:
        return BlockState(block_str)

    block_id, raw_props = block_str[:-1].split("[", 1)
    props: Dict[str, str] = {}
    for pair in raw_props.split(","):
        if "=" in pair:
            k, v = pair.split("=", 1)
            props[k.strip()] = v.strip()

    return BlockState(block_id, **props)


def input_cell() -> Cell:
    """1x2x2 lever input cell facing south (+Z)."""
    return Cell(
        name="input",
        blocks={
            (0, 0, 0): "minecraft:smooth_stone",
            (0, 1, 0): "minecraft:lever[face=floor,facing=south]",
            (0, 0, 1): "minecraft:smooth_stone",
            (0, 1, 1): "minecraft:redstone_wire[north=side,south=side]",
        },
        inputs={},
        outputs={"out": (0, 1, 1)},
    )


def nand_gate(num_inputs: int = 2) -> Cell:
    """Parametric N-input NAND gate facing south (+Z).
    Inputs sit at y=1, z=0; shared output bus sits at y=2, z=2.
    """
    blocks: Dict[Coord, str] = {}
    input_pins: Dict[str, Coord] = {}

    for i in range(num_inputs):
        x = i * 2

        # Input wire on solid block (z=0, y=1) explicitly pointing south into the torch block
        blocks[(x, 0, 0)] = "minecraft:smooth_stone"
        blocks[(x, 1, 0)] = "minecraft:redstone_wire[north=side,south=side]"

        # Solid block holding the inverting redstone torch (z=1, y=1..2)
        blocks[(x, 1, 1)] = "minecraft:smooth_stone"
        blocks[(x, 2, 1)] = "minecraft:redstone_torch"

        input_pins[ascii_lowercase[i]] = (x, 1, 0)

    # Shared output bus at z=2, y=2 tying all torches together (De Morgan's Law)
    max_x = (num_inputs - 1) * 2
    for x in range(max_x + 1):
        blocks[(x, 1, 2)] = "minecraft:smooth_stone"
        west = "side" if x > 0 else "none"
        east = "side"
        blocks[(x, 2, 2)] = f"minecraft:redstone_wire[west={west},east={east}]"

    return Cell(
        name=f"nand_{num_inputs}",
        blocks=blocks,
        inputs=input_pins,
        outputs={"out": (max_x, 2, 2)},
    )


def output_cell() -> Cell:
    """1x2x2 redstone lamp output cell facing south (+Z)."""
    return Cell(
        name="output",
        blocks={
            (0, 0, 0): "minecraft:smooth_stone",
            (0, 1, 0): "minecraft:redstone_wire[north=side,south=side]",
            (0, 0, 1): "minecraft:smooth_stone",
            (0, 1, 1): "minecraft:redstone_lamp",
        },
        inputs={"in": (0, 1, 0)},
        outputs={},
    )


def place_cell(
    world: Dict[Coord, str], cell: Cell, origin: Coord
) -> Tuple[Dict[str, Coord], Dict[str, Coord]]:
    """Stamps a Cell into the world grid at `origin` and returns (world_inputs, world_outputs)."""
    ox, oy, oz = origin
    for (dx, dy, dz), block in cell.blocks.items():
        world[(ox + dx, oy + dy, oz + dz)] = block

    world_in = {
        name: (ox + dx, oy + dy, oz + dz)
        for name, (dx, dy, dz) in cell.inputs.items()
    }
    world_out = {
        name: (ox + dx, oy + dy, oz + dz)
        for name, (dx, dy, dz) in cell.outputs.items()
    }
    return world_in, world_out


def export_litematic(world: Dict[Coord, str], filename: str, name: str = "rdl_circuit"):
    """Converts a sparse (x, y, z) -> block_str dictionary into a .litematic file."""
    min_x = min(c[0] for c in world)
    min_y = min(c[1] for c in world)
    min_z = min(c[2] for c in world)

    width = max(c[0] for c in world) - min_x + 1
    height = max(c[1] for c in world) - min_y + 1
    length = max(c[2] for c in world) - min_z + 1

    reg = Region(0, 0, 0, width, height, length)
    for (x, y, z), block_str in world.items():
        reg[x - min_x, y - min_y, z - min_z] = parse_block_state(block_str)

    schem = reg.as_schematic(
        name=name,
        author="RDL Compiler",
        description="Generated from Redstone Description Language",
    )
    schem.save(filename)


if __name__ == "__main__":
    # Smoke test: stamp two levers, a 2-input NAND gate, and a lamp
    world: Dict[Coord, str] = {}

    _, out_a = place_cell(world, input_cell(), (0, 0, 0))
    _, out_b = place_cell(world, input_cell(), (2, 0, 0))
    gate_in, gate_out = place_cell(world, nand_gate(2), (0, 0, 3))
    lamp_in, _ = place_cell(world, output_cell(), (2, 0, 7))

    # Manual wire bridge for testing:
    # 1. Connect lever outputs (z=1) to gate inputs (z=3) at y=1
    for x in (0, 2):
        world[(x, 0, 2)] = "minecraft:smooth_stone"
        world[(x, 1, 2)] = "minecraft:redstone_wire[north=side,south=side]"

    # 2. Step down gate output from (2, 2, 5) to lamp input at (2, 1, 7)
    world[(2, 1, 6)] = "minecraft:smooth_stone"
    world[(2, 2, 6)] = "minecraft:redstone_wire[north=side,south=side]"

    export_litematic(world, "nand_test.litematic", name="nand_test")
    print("Saved nand_test.litematic")
    print("Pin map:", {"a": out_a, "b": out_b, "gate_in": gate_in, "gate_out": gate_out, "lamp_in": lamp_in})