import unittest

from cells.mapping import map_netlist
from models.node import GateAssign, InputDecl
from netlist_builder import build_netlist
from placement.levelize import levelize
from placement.placer import place
from routing.grid import Grid
from routing.router import RoutingError, route


class PlacementRoutingTests(unittest.TestCase):
    def sample_netlist(self):
        return build_netlist([
            InputDecl("a", 1),
            InputDecl("b", 2),
            GateAssign("c", "nand", ["a", "b"], 3),
            GateAssign("d", "nand", ["c", "a"], 4),
            GateAssign(None, "out", ["d"], 5),
        ])

    def test_levels_follow_dependencies(self):
        netlist = self.sample_netlist()

        levels = levelize(netlist)

        self.assertEqual(0, levels["input_a"])
        self.assertEqual(0, levels["input_b"])
        self.assertEqual(1, levels["nand_c"])
        self.assertEqual(2, levels["nand_d"])
        self.assertEqual(3, levels["output_5"])

    def test_place_returns_origin_for_every_component(self):
        netlist = self.sample_netlist()
        cells = map_netlist(netlist)
        origins = place(netlist, cells)

        self.assertEqual(set(netlist.components), set(origins))
        self.assertTrue(all(len(origin) == 3 for origin in origins.values()))

    def test_grid_bounds_and_pin_access_are_initialized(self):
        netlist = self.sample_netlist()
        cells = map_netlist(netlist)
        origins = place(netlist, cells)
        grid = Grid(netlist, cells, origins)

        self.assertGreater(grid.max_x, grid.min_x)
        self.assertGreater(grid.max_z, grid.min_z)
        self.assertTrue(grid.access)

    def test_routes_every_multifanned_net(self):
        netlist = self.sample_netlist()
        cells = map_netlist(netlist)
        origins = place(netlist, cells, spacing=3, channels=[8, 8, 8])
        grid = Grid(netlist, cells, origins)

        routes = route(netlist, cells, origins, grid)

        for name, net in netlist.nets.items():
            if net.sinks:
                self.assertIn(name, routes)

    def test_routing_exposes_routing_error_type(self):
        self.assertTrue(issubclass(RoutingError, Exception))


if __name__ == "__main__":
    unittest.main()
