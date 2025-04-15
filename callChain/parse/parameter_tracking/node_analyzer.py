"""
Node analysis utilities for parameter tracking.
"""

from typing import Any

from tree_sitter import Node

from ..path_conditions.node_utils import build_node_map


def find_node_by_id(root_node: Node, target_id: int) -> Node | None:
    """
    Find a node by its ID in the syntax tree.

    Args:
        root_node: The root node of the syntax tree
        node_id: The ID of the node to find

    Returns:
        The node if found, None otherwise
    """
    if root_node.id == target_id:
        return root_node

    cursor = root_node.walk()

    if cursor.goto_first_child():
        while True:
            current_node = cursor.node
            if current_node.id == target_id:
                return current_node

            found_in_children = find_node_by_id(current_node, target_id)
            if found_in_children:
                return found_in_children

            if not cursor.goto_next_sibling():
                break

    return None


def get_nodes_before_line(
    cfg: list[tuple[dict[str, Any], list[Any]]], target_line: int
) -> list[dict[str, Any]]:
    """
    Get all nodes in the CFG that appear before a specific line.

    Args:
        cfg: The control flow graph
        target_line: The target line number

    Returns:
        List of node_info objects sorted by line number
    """
    nodes = []

    for node_info, _ in cfg:
        if node_info["start"].row < target_line:
            nodes.append(node_info)

    # Sort nodes by line number
    nodes.sort(key=lambda n: n["start"].row)
    return nodes


def is_included_assignment_expression(node: Node) -> bool:
    """
    Check if a node is or contains an assignment expression.

    Args:
        node: The node to check

    Returns:
        True if the node is or contains an assignment expression, False otherwise
    """
    if node.type == "assignment_expression":
        return True

    if node.type == "expression_statement":
        if node.child_count == 0:
            return False
        child = node.children[0]
        return child.type == "assignment_expression"

    return False


def get_nodes_in_path(
    cfg: list[tuple[dict[str, Any], list[Any]]],
    path: list[dict[str, Any]],
    call_line: int,
) -> list[dict[str, Any]]:
    """
    Get all nodes in a specific path ordered by execution order up to the call line.

    This is a simplified approach that assumes nodes in the path are executed
    in line number order, which is generally true for straight-line code.

    Args:
        cfg: The control flow graph
        path: A path from the entry point to the function call
        call_line: The line number of the function call

    Returns:
        List of node_info objects in the path
    """
    # Get all nodes that come before the call line
    all_nodes = get_nodes_before_line(cfg, call_line)

    # Extract branch nodes in the path
    branch_nodes = set()
    for branch_info in path:
        for node in all_nodes:
            if node["text"] == branch_info["condition"]:
                branch_nodes.add(node["id"])
                break

    # Build a set of nodes that could be executed in this path
    node_map = build_node_map(cfg)
    reachable_nodes = set()

    # Start with entry points
    entry_points = [
        node_info["id"]
        for node_info, _ in cfg
        if node_info["type"] == "function_definition"
    ]

    # Simple reachability analysis - mark nodes as reachable if they are
    # connected to entry points through edges aligned with path conditions
    def mark_reachable(node_id, visited=None):
        if visited is None:
            visited = set()

        if node_id in visited:
            return

        visited.add(node_id)
        reachable_nodes.add(node_id)

        # Find all nodes that can be reached from this node
        for other_node_info, parents in cfg:
            for parent_id, branch_condition in parents:
                # If this node is a direct parent
                if parent_id == node_id:
                    # If it's a branch node, check if the path follows this branch
                    if node_id in branch_nodes:
                        node_info = node_map[node_id][0]
                        branch_taken = False

                        # Check if this branch is taken in the path
                        for branch_info in path:
                            branch_text = branch_info["condition"]
                            condition = branch_info["value"]
                            if node_info["text"] == branch_text:
                                # If branch condition matches path condition
                                for parent_id2, branch_cond2 in parents:
                                    if (
                                        parent_id2 == node_id
                                        and branch_cond2 == condition
                                    ):
                                        mark_reachable(
                                            other_node_info["id"], visited
                                        )
                                        branch_taken = True
                                        break

                        # If branch is not explicitly in path, it's not reachable
                        if not branch_taken:
                            continue
                    else:
                        # Non-branch nodes - follow all edges
                        mark_reachable(other_node_info["id"], visited)

    # Mark all reachable nodes starting from entry points
    for entry_id in entry_points:
        mark_reachable(entry_id)

    # Filter nodes to only those that are reachable and come before the call
    result_nodes = [node for node in all_nodes if node["id"] in reachable_nodes]

    return result_nodes


def get_expression_statements_before_line(node: Node, line: int) -> list[Node]:
    """
    Get all expression statements before the given line from the given node.

    Args:
        node: The root node to start searching from
        line: The target line number

    Returns:
        List of expression_statement nodes before the target line
    """
    statements = []

    if node.child_count == 0:
        if node.type == "expression_statement" and node.start_point[0] < line:
            statements.append(node)
            return statements

    for child in node.children:
        if child.type == "expression_statement" and child.start_point[0] < line:
            statements.append(child)

    return sorted(statements, key=lambda x: x.start_point[0])


def get_expression_statements_before_line_recursive(
    node: Node, line: int
) -> list[Node]:
    """
    Get all expression statements before the given line from the given node and its children.

    Args:
        node: The root node to start searching from
        line: The target line number

    Returns:
        List of expression_statement nodes before the target line
    """
    statements = []

    def traverse(node: Node) -> None:
        if node.start_point[0] >= line:
            return

        if node.type == "expression_statement":
            statements.append(node)

        for child in node.children:
            traverse(child)

    traverse(node)
    return sorted(statements, key=lambda x: x.start_point[0])
