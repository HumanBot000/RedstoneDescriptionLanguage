from typing import List

from models.node import ASTNode, GateAssign, InputDecl
from models.token import Token


class Parser:
    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.position = 0
        self.temp_count = 0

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
        nodes: List[ASTNode] = []
        while self.peek().kind != 'EOF':
            if self.peek().kind == 'IN':
                nodes.append(self.parse_input())
            else:
                # nested gates are appended to nodes before the gate using them
                nodes.append(self.parse_gate(nodes))
        return nodes

    def parse_input(self) -> InputDecl:
        tok = self.eat('IN')
        ident = self.eat('IDENT')
        return InputDecl(name=ident.value, line=tok.line)

    def parse_gate(self, nodes: List[ASTNode]) -> GateAssign:
        target = None
        if self.peek().kind == 'IDENT':
            target = self.eat('IDENT')
            self.eat('EQ')

        gate, inputs = self.parse_call(nodes)

        return GateAssign(
            target=target.value if target else None,
            gate=gate.value,
            inputs=inputs,
            line=target.line if target else gate.line,
        )

    def parse_call(self, nodes: List[ASTNode]) -> tuple[Token, List[str]]:
        gate = self.eat('GATE')
        self.eat('LPAREN')
        inputs = [self.parse_operand(nodes)]

        while self.peek().kind == 'COMMA':
            self.eat('COMMA')
            inputs.append(self.parse_operand(nodes))

        self.eat('RPAREN')
        return gate, inputs

    def parse_operand(self, nodes: List[ASTNode]) -> str:
        """Signal name of an operand: an identifier or a nested gate."""
        if self.peek().kind != 'GATE':
            return self.eat('IDENT').value

        gate, inputs = self.parse_call(nodes)
        if gate.value == 'out':
            raise SyntaxError(f"Line {gate.line}: out() cannot be nested")

        # '$' is rejected by the lexer, so this never collides with a user signal
        name = f'${self.temp_count}'
        self.temp_count += 1
        nodes.append(GateAssign(target=name, gate=gate.value, inputs=inputs, line=gate.line))
        return name


if __name__ == '__main__':
    parser = Parser(tokens=[Token(kind='IN', value='in', line=1), Token(kind='IDENT', value='a', line=1), Token(kind='GATE', value='out', line=2), Token(kind='LPAREN', value='(', line=2), Token(kind='IDENT', value='a', line=2), Token(kind='RPAREN', value=')', line=2), Token(kind='EOF', value='', line=3)])
    print(parser.parse())