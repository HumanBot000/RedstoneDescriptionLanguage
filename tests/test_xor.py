import itertools
import unittest

from cells.cell import PIN_Y
from cells.mapping import map_to_cell
from cells.xor_cell import xor_cell
from compile import compile_source
from lexer import lex
from lower import lower
from models.component import XOR
from models.node import GateAssign, InputDecl
from netlist_builder import build_netlist

STEPS = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0)}


def step(pos, offset):
    return tuple(a + b for a, b in zip(pos, offset))


def facing(state):
    """Offset towards the input side of a repeater or comparator."""
    return STEPS[state.split("facing=")[1].split(",")[0].rstrip("]")]


def simulate(cell, strengths):
    """Signal strength at OUT. Static model: flat dust, repeaters, subtracting comparators."""
    blocks = {pos: state for pos, state in cell.blocks.items() if pos[1] == PIN_Y}
    level = dict.fromkeys(blocks, 0)
    injected = {cell.pins[f"IN{i}"]: value for i, value in enumerate(strengths)}

    def received(source, target):
        """What `source` delivers into the neighbouring position `target`."""
        state = blocks.get(source)
        if state is None:
            return 0
        if "redstone_wire" not in state:
            x, y, z = facing(state)
            if step(source, (-x, -y, -z)) != target:
                return 0  # diodes only power the block in front of them
        return level[source]

    for _ in range(100):
        new = {}
        for pos, state in blocks.items():
            if "redstone_wire" in state:
                strongest = injected.get(pos, 0)
                for offset in STEPS.values():
                    source = step(pos, offset)
                    loss = 1 if "redstone_wire" in blocks.get(source, "") else 0
                    strongest = max(strongest, received(source, pos) - loss)
                new[pos] = strongest
                continue
            x, y, z = facing(state)
            back = received(step(pos, (x, y, z)), pos)
            if "repeater" in state:
                new[pos] = 15 if back else 0
            else:
                side = max(received(step(pos, offset), pos) for offset in ((z, y, x), (-z, y, -x)))
                new[pos] = max(back - side, 0)
        if new == level:
            return level[cell.pins["OUT"]]
        level = new
    raise AssertionError("signal does not settle")


def inputs(*names):
    return [InputDecl(name, 1) for name in names]


class XorCellTests(unittest.TestCase):
    def test_truth_table_for_all_input_strengths(self):
        cell = xor_cell()
        for a, b in itertools.product(range(16), repeat=2):
            with self.subTest(a=a, b=b):
                out = simulate(cell, [a, b])
                if bool(a) != bool(b):
                    self.assertGreaterEqual(out, cell.output_strength)
                else:
                    self.assertEqual(0, out)

    def test_rejects_other_input_counts(self):
        for count in (1, 3):
            with self.subTest(count=count), self.assertRaises(ValueError):
                xor_cell(count)

    def test_netlist_component_maps_to_matching_cell(self):
        netlist = build_netlist(inputs("a", "b") + [GateAssign("c", "xor", ["a", "b"], 3)])
        component = netlist.components["xor_c"]
        self.assertIsInstance(component, XOR)
        self.assertEqual({"IN0", "IN1", "OUT"}, set(map_to_cell(component).pins))


class XorLoweringTests(unittest.TestCase):
    def lowered(self, names, gates):
        nodes = lower(inputs(*names) + gates)[len(names):]
        return [(node.target, node.gate, node.inputs) for node in nodes]

    def test_two_inputs_are_unchanged(self):
        gate = GateAssign("d", "xor", ["a", "b"], 2)
        self.assertEqual([("d", "xor", ["a", "b"])], self.lowered("ab", [gate]))

    def test_four_inputs_form_a_balanced_tree(self):
        gate = GateAssign("d", "xor", ["a", "b", "c", "e"], 2)
        self.assertEqual([("$x0", "xor", ["a", "b"]),
                          ("$x1", "xor", ["c", "e"]),
                          ("d", "xor", ["$x0", "$x1"])], self.lowered("abce", [gate]))

    def test_deep_signal_is_combined_last(self):
        gates = [GateAssign("deep", "and", ["a", "b"], 2),
                 GateAssign("$0", "and", ["deep", "a"], 3),
                 GateAssign("d", "xor", ["$0", "a", "b"], 3)]
        self.assertEqual([("$x0", "xor", ["a", "b"]),
                          ("d", "xor", ["$x0", "$0"])], self.lowered("ab", gates)[2:])

    def test_rejects_single_input(self):
        with self.assertRaises(SyntaxError):
            lower(inputs("a") + [GateAssign("d", "xor", ["a"], 2)])


class XorCompileTests(unittest.TestCase):
    def test_lexes_xor_as_gate(self):
        self.assertEqual("GATE", lex("c = xor(a, b)")[2].kind)

    def test_compiles_and_routes(self):
        routes = compile_source("in a\nin b\nc = xor(a, b)\nout(c)\n")[3]
        self.assertEqual({"a", "b", "c"}, set(routes))

    def test_compiles_three_inputs(self):
        routes = compile_source("in a\nin b\nin c\nd = xor(a, b, c)\nout(d)\n", shrink=False)[3]
        self.assertEqual({"a", "b", "c", "$x0", "d"}, set(routes))


if __name__ == "__main__":
    unittest.main()
