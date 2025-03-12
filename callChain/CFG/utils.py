"""
Utility functions for CFG generation.
"""

from tree_sitter import Node

# Define type aliases
NodeInfo = dict[str, str | int | bool | list[tuple[int, int]]]
Edges = list[tuple[str, str]]
Nodes = list[tuple[NodeInfo, str]]
CFG_GRAPH = list[tuple[NodeInfo, Edges]]


def text(node: Node) -> str:
    """Get the text content of a node."""
    if node is None:
        return ""
    return node.text.decode("utf8")


def get_break_continue_node(node: Node) -> tuple[list[Node], list[Node]]:
    """Find all break and continue nodes within a loop and return them."""
    break_nodes, continue_nodes = [], []
    for child in node.children:
        if child.type == "break_statement":
            break_nodes.append(child)
        elif child.type == "continue_statement":
            continue_nodes.append(child)
        # Skip nested loops
        elif child.type not in [
            "for_statement",
            "foreach_statement",
            "while_statement",
            "do_statement",
            "switch_statement",
        ]:
            b_node, c_nodes = get_break_continue_node(child)
            break_nodes.extend(b_node)
            continue_nodes.extend(c_nodes)
    return break_nodes, continue_nodes


def get_edge(in_nodes: Nodes) -> Edges:
    """Convert input nodes to edges list."""
    edge = []
    for in_node in in_nodes:
        parent, label = in_node
        parent_id = parent["id"]
        edge.append((parent_id, label))
    return edge
