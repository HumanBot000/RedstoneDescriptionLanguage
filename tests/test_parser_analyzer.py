import unittest

from analyzer import analyze
from lexer import lex
from models.node import GateAssign, InputDecl
from parser import Parser


class ParserAnalyzerTests(unittest.TestCase):
    def parse(self, source):
        return Parser(lex(source)).parse()

    def test_parses_inputs_and_gate_assignments(self):
        nodes = self.parse("in a\nb = nand(a, a)\nout(b)")

        self.assertEqual(
            [
                InputDecl("a", 1),
                GateAssign("b", "nand", ["a", "a"], 2),
                GateAssign(None, "out", ["b"], 3),
            ],
            nodes,
        )

    def test_parses_supported_logic_gate_names(self):
        nodes = self.parse(
            "in a\nin b\nx = and(a,b)\ny = or(a,b)\n"
            "z = xor(a,b)\nn = not(a)"
        )

        self.assertEqual(
            ["and", "or", "xor", "not"],
            [node.gate for node in nodes[2:]],
        )

    def test_accepts_input_names_after_keyword_case(self):
        nodes = self.parse("in inside\ninside = nand(inside)")

        self.assertEqual("inside", nodes[0].name)
        self.assertEqual("inside", nodes[1].target)

    def test_rejects_missing_input_identifier(self):
        with self.assertRaisesRegex(SyntaxError, "Expected IDENT"):
            self.parse("in")

    def test_rejects_duplicate_input_definition(self):
        with self.assertRaisesRegex(SyntaxError, "Identifier a already defined earlier"):
            analyze(self.parse("in a\nin a"))

    def test_rejects_duplicate_gate_target(self):
        nodes = self.parse("in a\nb = nand(a)\nb = nand(a)")

        with self.assertRaisesRegex(SyntaxError, "Identifier b already defined earlier"):
            analyze(nodes)

    def test_rejects_undefined_input(self):
        with self.assertRaisesRegex(SyntaxError, "Identifier b is not defined at this time"):
            analyze(self.parse("in a\nc = nand(a, b)"))

    def test_rejects_output_with_wrong_arity(self):
        nodes = self.parse("in a\nout(a, a)")

        with self.assertRaisesRegex(SyntaxError, "Output gate may only have one input"):
            analyze(nodes)

    def test_accepts_valid_multi_level_circuit(self):
        nodes = self.parse("in a\nin b\nc = nand(a, b)\nout(c)")

        analyze(nodes)


if __name__ == "__main__":
    unittest.main()
