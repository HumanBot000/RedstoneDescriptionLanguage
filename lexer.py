from typing import List

from models.token import Token


def lex(source: str) -> List[Token]:
    tokens: List[Token] = []
    position = 0
    line_number = 1
    punctuation_kinds = {
        "=": "EQ",
        "(": "LPAREN",
        ")": "RPAREN",
        ",": "COMMA",
    }

    while position < len(source):
        character = source[position]

        if character in " \t\r":
            position += 1
        elif character == "\n":
            line_number += 1
            position += 1
        elif character == "#":
            while position < len(source) and source[position] != "\n":
                position += 1
        elif character in punctuation_kinds:
            token_kind = punctuation_kinds[character]
            tokens.append(Token(token_kind, character, line_number))
            position += 1
        elif character.isalpha() or character == "_":
            word_start = position
            while position < len(source):
                word_character = source[position]
                if not (word_character.isalnum() or word_character == "_"):
                    break
                position += 1

            word = source[word_start:position]
            if word == "in":
                tokens.append(Token("IN", word, line_number))
            elif word in ("nand", "and", "or", "xor", "not", "out"):
                tokens.append(Token("GATE", word, line_number))
            else:
                tokens.append(Token("IDENT", word, line_number))
        else:
            raise SyntaxError(
                f"Line {line_number}: Unexpected character '{character}'"
            )

    tokens.append(Token("EOF", "", line_number))
    return tokens

if __name__ == '__main__':
    with open("example.rdl","r") as example:
        print(lex(example.read()))