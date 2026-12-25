from typing import List

from models.token import Token


def lex(source: str) -> List[Token]:
    tokens = []
    i, line = 0, 1
    while i < len(source):
        ch = source[i]
        if ch in ' \t\r':
            i += 1
        elif ch == '\n':
            line += 1
            i += 1
        elif ch == '#':  # Skip comments
            while i < len(source) and source[i] != '\n':
                i += 1
        elif ch in '=(),':  # Typeset
            kinds = {'=': 'EQ', '(': 'LPAREN', ')': 'RPAREN', ',': 'COMMA'}
            tokens.append(Token(kinds[ch], ch, line))
            i += 1
        elif ch.isalpha() or ch == '_':
            start = i
            while i < len(source) and (source[i].isalnum() or source[i] == '_'):
                i += 1
            word = source[start:i]
            if word == 'in':
                tokens.append(Token('IN', word, line))
            elif word in ['nand']:
                tokens.append(Token('GATE', word, line))
            else:
                tokens.append(Token('IDENT', word, line))
        else:
            raise SyntaxError(f"Line {line}: Unexpected character '{ch}'")
    tokens.append(Token('EOF', '', line))
    return tokens

if __name__ == '__main__':
    with open("example.rdl","r") as example:
        print(lex(example.read()))