import unittest

from analyzer import analyze
from cells.mapping import map_netlist, map_to_cell
from cells.nand_cell import nand_cell
from models.component import (
    AND,
    OR,
    Component,
    Input,
    NAND,
    NOT,
    Output,
    VariableInputGate,
)
from models.node import GateAssign, InputDecl
from models.netlist import PinRef
from netlist_builder import build_netlist


class NetlistAndCellTests(unittest.TestCase):
    def test_builds_components_and_nets(self):
        netlist = build_netlist([
            InputDecl("a", 1),
            InputDecl("b", 2),
            GateAssign("c", "nand", ["a", "b"], 3),
            GateAssign(None, "out", ["c"], 4),
        ])

        self.assertEqual({"input_a", "input_b", "nand_c", "output_4"},
                         set(netlist.components))
        self.assertIsInstance(netlist.components["nand_c"], NAND)
        self.assertEqual(PinRef("input_a", "OUT"),
                         netlist.nets["a"].driver)
        self.assertEqual(PinRef("nand_c", "IN0"),
                         netlist.nets["a"].sinks[0])
        self.assertEqual(PinRef("output_4", "IN"),
                         netlist.nets["c"].sinks[0])

    def test_maps_every_component_to_matching_cell(self):
        netlist = build_netlist([
            InputDecl("a", 1),
            GateAssign("b", "nand", ["a"], 2),
            GateAssign(None, "out", ["b"], 3),
        ])
        cells = map_netlist(netlist)

        self.assertEqual({"input_a", "nand_b", "output_3"}, set(cells))
        self.assertEqual({"OUT"}, set(cells["input_a"].pins))
        self.assertEqual({"IN0", "OUT"}, set(cells["nand_b"].pins))
        self.assertEqual({"IN"}, set(cells["output_3"].pins))

    def test_nand_accepts_supported_input_counts(self):
        for count in (1, 2, 15):
            with self.subTest(count=count):
                cell = nand_cell(count)
                self.assertEqual(count, sum(pin.startswith("IN") for pin in cell.pins))

    def test_nand_rejects_out_of_range_input_counts(self):
        for count in (0, 16):
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    nand_cell(count)

    def test_builds_variable_size_logic_gates_and_unary_not(self):
        netlist = build_netlist([
            InputDecl("a", 1),
            InputDecl("b", 2),
            InputDecl("c", 3),
            GateAssign("all", "and", ["a", "b", "c"], 4),
            GateAssign("any", "or", ["a", "b", "c"], 5),
            GateAssign("parity", "xor", ["a", "b", "c"], 6),
            GateAssign("inverse", "not", ["all"], 7),
        ])

        self.assertIsInstance(netlist.components["and_all"], AND)
        self.assertIsInstance(netlist.components["and_all"], VariableInputGate)
        self.assertNotIsInstance(netlist.components["and_all"], NAND)
        self.assertIsInstance(netlist.components["or_any"], OR)
        self.assertIsInstance(netlist.components["or_any"], VariableInputGate)
        self.assertNotIsInstance(netlist.components["or_any"], NAND)
        self.assertIsInstance(netlist.components["not_inverse"], NOT)
        self.assertEqual(3, sum(
            port.id.startswith("IN")
            for port in netlist.components["and_all"].ports
        ))
        self.assertEqual(8, sum(
            type(component) is NAND
            for component in netlist.components.values()
        ))
        self.assertEqual(
            "OUT",
            netlist.nets["parity"].driver.port,
        )

        cells = map_netlist(netlist)
        self.assertEqual(
            {"IN0", "IN1", "IN2", "OUT"},
            set(cells["and_all"].pins),
        )
        self.assertEqual(
            {"IN0", "IN1", "IN2", "OUT"},
            set(cells["or_any"].pins),
        )
        self.assertEqual(3, cells["or_any"].size[2])
        self.assertEqual(
            3,
            sum(block.startswith("minecraft:repeater") for block in cells["or_any"].blocks.values()),
        )
        self.assertEqual({"IN0", "OUT"}, set(cells["not_inverse"].pins))

    def test_not_requires_exactly_one_input(self):
        with self.assertRaisesRegex(SyntaxError, "NOT gate requires exactly one input"):
            analyze([
                InputDecl("a", 1),
                InputDecl("b", 2),
                GateAssign("c", "not", ["a", "b"], 3),
            ])

    def test_single_input_xor_is_a_wire_alias(self):
        netlist = build_netlist([
            InputDecl("a", 1),
            GateAssign("same", "xor", ["a"], 2),
        ])

        self.assertEqual(netlist.nets["a"].driver, netlist.nets["same"].driver)
        self.assertEqual({"input_a"}, set(netlist.components))

    def test_map_to_cell_rejects_unknown_component_type(self):
        class Unknown(Component):
            pass

        with self.assertRaises(KeyError):
            map_to_cell(Unknown("unknown"))


if __name__ == "__main__":
    unittest.main()
