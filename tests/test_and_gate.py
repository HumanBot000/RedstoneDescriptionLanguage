import itertools
import unittest

from cells.and_cell import MAX_INPUTS, and_cell
from cells.mapping import map_to_cell
from compile import compile_source
from lexer import lex
from models.component import AND
from models.node import GateAssign, InputDecl
from netlist_builder import build_netlist

SIDES = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0)}


def step(pos, side):
    return tuple(a + b for a, b in zip(pos, SIDES[side]))


def simulate(cell, values):
    """Signal strength at OUT. Static model: only dust and south-facing wall torches."""
    wires = [pos for pos, state in cell.blocks.items() if "redstone_wire" in state]
    torches = [pos for pos, state in cell.blocks.items() if "wall_torch" in state]
    lit = dict.fromkeys(torches, False)

    # two inverters in series settle after two passes; the third confirms it
    for _ in range(3):
        level = dict.fromkeys(wires, 0)
        for i, value in enumerate(values):
            if value:
                level[cell.pins[f"IN{i}"]] = 15
        for torch in torches:
            if lit[torch]:
                level[step(torch, "south")] = 15

        for _ in range(15):  # spread along the dust, losing 1 per block
            for wire in wires:
                for side in SIDES:
                    neighbour = step(wire, side)
                    if neighbour in level:
                        level[wire] = max(level[wire], level[neighbour] - 1)

        for torch in torches:
            support = step(torch, "north")
            lit[torch] = not any(
                level[wire] > 0 and f"{side}=side" in cell.blocks[wire] and step(wire, side) == support
                for wire in wires for side in SIDES
            )

    return level[cell.pins["OUT"]]


class AndGateTests(unittest.TestCase):
    def test_truth_table(self):
        for count in range(1, 7):
            cell = and_cell(count)
            for values in itertools.product((False, True), repeat=count):
                with self.subTest(values=values):
                    self.assertEqual(15 if all(values) else 0, simulate(cell, values))

    def test_single_low_input_is_detected_at_every_position(self):
        # covers the outer inputs, whose signal travels farthest on the bus
        for count in range(7, MAX_INPUTS + 1):
            cell = and_cell(count)
            self.assertEqual(15, simulate(cell, [True] * count))
            for low in range(count):
                with self.subTest(count=count, low=low):
                    self.assertEqual(0, simulate(cell, [i != low for i in range(count)]))

    def test_rejects_out_of_range_input_counts(self):
        for count in (0, MAX_INPUTS + 1):
            with self.subTest(count=count), self.assertRaises(ValueError):
                and_cell(count)

    def test_lexes_and_as_gate(self):
        self.assertEqual("GATE", lex("c = and(a, b)")[2].kind)

    def test_netlist_component_maps_to_matching_cell(self):
        netlist = build_netlist([
            InputDecl("a", 1),
            InputDecl("b", 2),
            GateAssign("c", "and", ["a", "b"], 3),
        ])
        component = netlist.components["and_c"]

        self.assertIsInstance(component, AND)
        self.assertEqual({"IN0", "IN1", "OUT"}, set(map_to_cell(component).pins))

    def test_compiles_and_routes(self):
        source = "in a\nin b\nc = and(a, b)\nout(c)\n"
        routes = compile_source(source)[3]
        self.assertEqual({"a", "b", "c"}, set(routes))


if __name__ == "__main__":
    unittest.main()
