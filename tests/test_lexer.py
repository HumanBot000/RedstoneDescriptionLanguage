import unittest

from lexer import lex


class LexerTests(unittest.TestCase):
    def test_empty_source_returns_eof(self):
        tokens = lex("")

        self.assertEqual(1, len(tokens))
        self.assertEqual("EOF", tokens[0].kind)
        self.assertEqual(1, tokens[0].line)

    def test_lexes_example_language_constructs(self):
        tokens = lex("in alpha\nsum = nand(alpha, beta) # comment\nout(sum)")

        kinds = [token.kind for token in tokens]
        values = [token.value for token in tokens]

        self.assertEqual(
            ["IN", "IDENT", "IDENT", "EQ", "GATE", "LPAREN", "IDENT",
             "COMMA", "IDENT", "RPAREN", "GATE", "LPAREN", "IDENT",
             "RPAREN", "EOF"],
            kinds,
        )
        self.assertEqual("sum", values[2])
        self.assertEqual(3, tokens[-1].line)

    def test_tracks_line_numbers(self):
        tokens = lex("in a\n\nout(a)")

        self.assertEqual([1, 1, 3, 3, 3, 3, 3], [token.line for token in tokens])

    def test_allows_identifiers_with_digits_and_underscores(self):
        tokens = lex("in signal_2")

        self.assertEqual("IDENT", tokens[1].kind)
        self.assertEqual("signal_2", tokens[1].value)

    def test_rejects_unexpected_character(self):
        with self.assertRaisesRegex(SyntaxError, "Line 1: Unexpected character '@'"):
            lex("in @")


if __name__ == "__main__":
    unittest.main()
