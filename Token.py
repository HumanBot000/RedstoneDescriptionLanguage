from dataclasses import dataclass


@dataclass
class Token:
    kind: str   # 'IN', 'IDENT', 'GATE', 'EQ', 'LPAREN', 'RPAREN', 'COMMA', 'EOF'
    value: str
    line: int
