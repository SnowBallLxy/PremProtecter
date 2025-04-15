"""
Node finding and mapping utilities for CFG analysis.
"""

from collections import defaultdict
from typing import Any


def find_statement_at_row(
    cfg: list[tuple[dict[str, Any], list[Any]]], row: int
) -> dict[str, Any] | None:
    """
    Find the statement at the specified row in the CFG.

    Args:
        cfg: The control flow graph
        row: The row number to find

    Returns:
        The statement node dictionary or None if not found
    """
    matching_nodes = []

    for node_info, _ in cfg:
        start_row = node_info["start"].row
        end_row = node_info["end"].row

        # Check if the row is within the range of this node
        if start_row <= row <= end_row:
            matching_nodes.append(node_info)

    if not matching_nodes:
        return None

    # Find the most specific node (smallest range)
    matching_nodes.sort(key=lambda n: n["end"].row - n["start"].row)
    return matching_nodes[0]


def build_node_map(
    cfg: list[tuple[dict[str, Any], list[Any]]],
) -> dict[str, tuple[dict[str, Any], list[Any]]]:
    """
    Build a map from node ID to node information and parents for quick lookup.

    Args:
        cfg: The control flow graph

    Returns:
        A dictionary mapping node ID to (node_info, parents) tuple
    """
    node_map = {}
    for node_info, parents in cfg:
        node_map[node_info["id"]] = (node_info, parents)
    return node_map


def build_node_children_map(
    cfg: list[tuple[dict[str, Any], list[Any]]],
) -> dict[str, list[tuple[str, str]]]:
    """
    Build a map of node ID to its children with branch conditions.

    Args:
        cfg: The control flow graph

    Returns:
        A dictionary mapping node ID to a list of (child_id, branch_condition) tuples
    """
    children_map = defaultdict(list)

    for node_info, parents in cfg:
        node_id = node_info["id"]
        for parent_id, branch_condition in parents:
            children_map[parent_id].append((node_id, branch_condition))

    return children_map
