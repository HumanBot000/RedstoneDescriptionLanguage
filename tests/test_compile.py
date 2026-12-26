import unittest

from compile import MIN_CHANNEL, compile_source
from emitter import build_blocks


class CompileTests(unittest.TestCase):
    def test_shrinks_a_straight_wire(self):
        blocks = build_blocks(*compile_source("in a\nout(a)"))

        dust = [b for b in blocks.values() if "redstone_wire" in b]
        self.assertEqual(MIN_CHANNEL + 2, len(dust))

    def test_wires_of_different_nets_never_touch(self):
        source = "in a\nin b\nin c\nin d\ne = nand(a,b)\nf = nand(e,b)\ng = nand(c,e)\nh = nand(g,d)\nout(g)\nout(h)"
        netlist, cells, origins, routes = compile_source(source)

        owner = {node.pos: name for name, nodes in routes.items() for node in nodes}
        for name, net in netlist.nets.items():
            for pin in [net.driver, *net.sinks]:
                cell = cells[pin.component]
                ox, oy, oz = origins[pin.component]
                px, py, pz = cell.pins[pin.port]
                owner[(ox + px, oy + py, oz + pz)] = name
        for (x, y, z), name in owner.items():
            for dx, dz in ((1, 0), (0, 1)):
                for dy in (-1, 0, 1):
                    other = owner.get((x + dx, y + dy, z + dz), name)
                    self.assertEqual(name, other, (x, y, z))


if __name__ == "__main__":
    unittest.main()
