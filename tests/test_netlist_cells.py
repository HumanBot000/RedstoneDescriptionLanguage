import unittest

from cells.mapping import map_netlist, map_to_cell
from cells.nand_cell import nand_cell
from cells.or_cell import or_cell
from models.component import Component, Input, NAND, Output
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

    def test_or_isolates_every_input_with_a_repeater(self):
        for count in (1, 2, 14):
            with self.subTest(count=count):
                cell = or_cell(count)
                for i in range(count):
                    x, y, z = cell.pins[f"IN{i}"]
                    self.assertIn("repeater[facing=north", cell.blocks[(x, y, z + 1)])

    def test_or_rejects_out_of_range_input_counts(self):
        for count in (0, 15):
            with self.subTest(count=count):
                with self.assertRaises(ValueError):
                    or_cell(count)

    def test_map_to_cell_rejects_unknown_component_type(self):
        class Unknown(Component):
            pass

        with self.assertRaises(KeyError):
            map_to_cell(Unknown("unknown"))


if __name__ == "__main__":
    unittest.main()
