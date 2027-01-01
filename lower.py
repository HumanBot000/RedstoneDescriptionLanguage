import heapq

from models.node import ASTNode, GateAssign, InputDecl


def lower(nodes: list[ASTNode]) -> list[ASTNode]:
    """Split n-ary XOR into 2-input gates, combining the shallowest signals first."""
    depth: dict[str, int] = {}
    result: list[ASTNode] = []
    temps = 0

    for node in nodes:
        if isinstance(node, InputDecl):
            depth[node.name] = 0
            result.append(node)
            continue
        if node.gate == "out":
            result.append(node)
            continue
        if node.gate != "xor":
            depth[node.target] = 1 + max(depth[name] for name in node.inputs)
            result.append(node)
            continue
        if len(node.inputs) < 2:
            raise SyntaxError(f"Line {node.line}: xor needs at least two inputs")

        # (depth, position, name): position keeps the written order on ties
        heap = [(depth[name], i, name) for i, name in enumerate(node.inputs)]
        heapq.heapify(heap)
        position = len(heap)
        while len(heap) > 1:
            first_depth, _, first = heapq.heappop(heap)
            second_depth, _, second = heapq.heappop(heap)
            if heap:
                name = f"$x{temps}"
                temps += 1
            else:
                name = node.target  # the last gate keeps the user's name
            depth[name] = 1 + max(first_depth, second_depth)
            result.append(GateAssign(name, "xor", [first, second], node.line))
            heapq.heappush(heap, (depth[name], position, name))
            position += 1

    return result
