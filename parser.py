import secrets
from typing import List

from models.node import ASTNode, GateAssign, InputDecl
from models.token import Token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.position = 0

    def peek(self) -> Token:
        return self.tokens[self.position]

    def eat(self, expected_kind: str) -> Token:
        token = self.peek()
        if token.kind != expected_kind:
            raise SyntaxError(
                f"Line {token.line}: Expected {expected_kind}, "
                f"got {token.kind} ('{token.value}')"
            )
        self.position += 1
        return token

    def parse(self) -> List[ASTNode]:
        nodes = []
        while self.peek().kind != 'EOF':
            if self.peek().kind == 'IN':
                nodes.append(self.parse_input())
            else:
                nodes.append(self.parse_gate())
        return nodes

    def parse_input(self) -> InputDecl:
        tok = self.eat('IN')
        ident = self.eat('IDENT')
        return InputDecl(name=ident.value, line=tok.line)

    def parse_gate(self) -> GateAssign:
        target = None
        if self.peek().kind == 'IDENT':
            target = self.eat('IDENT')
            self.eat('EQ')
            gate = self.eat('GATE')
        else:
            gate = self.eat('GATE')

        line = gate.line

        self.eat('LPAREN')
        inputs = [self.eat('IDENT').value]

        while self.peek().kind == 'COMMA':
            self.eat('COMMA')
            inputs.append(self.eat('IDENT').value)

        self.eat('RPAREN')

        return GateAssign(
            target=target.value if target else None,
            gate=gate.value,
            inputs=inputs,
            line=target.line if target else line,
        )
if __name__ == '__main__':
    parser = Parser(tokens=[Token(kind='IN', value='in', line=1), Token(kind='IDENT', value='a', line=1), Token(kind='GATE', value='out', line=2), Token(kind='LPAREN', value='(', line=2), Token(kind='IDENT', value='a', line=2), Token(kind='RPAREN', value=')', line=2), Token(kind='EOF', value='', line=3)])
    print(parser.parse())