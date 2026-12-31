import itertools
import unittest
from pathlib import Path

from analyzer import analyze
from compile import compile_source
from lexer import lex
from models.node import GateAssign, InputDecl
from netlist_builder import build_netlist
from parser import Parser

LOGIC = {"and": all, "or": any, "nand": lambda values: not all(values)}


def parse(source):
    return Parser(lex(source)).parse()


def evaluate(nodes, inputs):
    """Logic values of the out() statements, in source order."""
    signals, outputs = dict(inputs), []
    for node in nodes:
        if isinstance(node, GateAssign):
            values = [signals[name] for name in node.inputs]
            if node.gate == "out":
                outputs.append(values[0])
            else:
                signals[node.target] = LOGIC[node.gate](values)
    return outputs


class NestedGateTests(unittest.TestCase):
    def test_inner_gate_comes_before_outer_gate(self):
        self.assertEqual(
            [
                InputDecl("a", 1),
                InputDecl("b", 2),
                GateAssign("$0", "nand", ["a"], 3),
                GateAssign("x", "nand", ["$0", "b"], 3),
            ],
            parse("in a\nin b\nx = nand(nand(a), b)"),
        )

    def test_siblings_and_deep_nesting(self):
        nodes = parse("in a\nx = or(and(a, nand(a)), nand(or(a)))")

        self.assertEqual(
            [
                ("$0", "nand", ["a"]),
                ("$1", "and", ["a", "$0"]),
                ("$2", "or", ["a"]),
                ("$3", "nand", ["$2"]),
                ("x", "or", ["$1", "$3"]),
            ],
            [(node.target, node.gate, node.inputs) for node in nodes[1:]],
        )

    def test_temporaries_stay_unique_across_statements(self):
        nodes = parse("in a\nx = nand(nand(a))\ny = nand(nand(a))")

        self.assertEqual(["$0", "x", "$1", "y"], [node.target for node in nodes[1:]])

    def test_multiline_nesting_keeps_line_numbers(self):
        nodes = parse("in a\nx = or(\n  nand(a),\n  a\n)")

        self.assertEqual([1, 3, 2], [node.line for node in nodes])

    def test_nesting_inside_out(self):
        nodes = parse("in a\nout(nand(a))")

        analyze(nodes)
        self.assertEqual(GateAssign(None, "out", ["$0"], 2), nodes[-1])

    def test_rejects_nested_out(self):
        with self.assertRaisesRegex(SyntaxError, "out\\(\\) cannot be nested"):
            parse("in a\nx = nand(out(a))")

    def test_rejects_malformed_nesting(self):
        for source in ("x = and(or(a), b", "x = and(or a, b)", "x = and(or(), b)",
                       "x = and(nand, b)", "x = and(y = or(a), b)"):
            with self.subTest(source=source), self.assertRaises(SyntaxError):
                parse(source)

    def test_rejects_undefined_signal_in_nested_gate(self):
        with self.assertRaisesRegex(SyntaxError, "Identifier b is not defined"):
            analyze(parse("in a\nx = and(a, nand(b))"))

    def test_user_cannot_write_generated_names(self):
        with self.assertRaisesRegex(SyntaxError, "Unexpected character"):
            lex("in $0")

    def test_netlist_connects_nested_gate(self):
        netlist = build_netlist(parse("in a\nx = and(a, nand(a))"))

        self.assertEqual("nand_$0", netlist.nets["$0"].driver.component)
        self.assertEqual(["and_x"], [pin.component for pin in netlist.nets["$0"].sinks])

    def test_compiles_and_routes_nested_gates(self):
        routes = compile_source("in a\nin b\nout(and(or(a, b), nand(a, b)))")[3]

        self.assertEqual({"a", "b", "$0", "$1", "$2"}, set(routes))


if __name__ == "__main__":
    unittest.main()