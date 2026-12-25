from typing import List

from models.node import ASTNode, GateAssign, InputDecl


def analyze(nodes: List[ASTNode]):
    defined = set()
    for node in nodes:
        if isinstance(node, InputDecl):
            if node.name in defined:
                raise SyntaxError(f"Line {node.line}: Identifier {node.name} already defined earlier")
            defined.add(node.name)
            continue
        if isinstance(node, GateAssign):
            if node.target in defined:
                raise SyntaxError(f"Line {node.line}: Identifier {node.target} already defined earlier")
            for input in node.inputs:
                if input not in defined:
                    raise SyntaxError(f"Line {node.line}: Identifier {input} is not defined at this time")
            defined.add(node.target)
            continue


if __name__ == '__main__':
    analyze([InputDecl(name='a', line=1), InputDecl(name='b', line=2),
             GateAssign(target='out', gate='nand', inputs=['a', 'b'], line=3)])
    analyze([InputDecl(name='a', line=1), InputDecl(name='b', line=2),
             GateAssign(target='out', gate='nand', inputs=['a', 'b','c'], line=3)])
