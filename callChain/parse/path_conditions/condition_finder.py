"""
Main path condition finder module.
"""

from typing import Any

from .node_utils import find_statement_at_row
from .path_tracer import trace_path_to_statement


def find_path_conditions(
    cfg: list[tuple[dict[str, Any], list[Any]]], row: int
) -> tuple[dict[str, Any] | None, list[list[dict[str, Any]]]]:
    """
    Find the statement at the specified row and all branch conditions that lead to it.

    Args:
        cfg: The control flow graph
        row: The row number to find

    Returns:
        A tuple of (statement_node, path_conditions) where path_conditions is a list of paths,
        and each path is a list of branch condition dictionaries
    """
    # Find the statement at the specified row
    statement = find_statement_at_row(cfg, row)
    if not statement:
        return None, []

    # Trace all possible paths to this statement
    all_paths = trace_path_to_statement(cfg, statement["id"])

    # Remove duplicate paths and ensure we have the most complete information
    unique_paths = []
    seen = set()

    for path in all_paths:
        # Create a hashable representation of the path
        path_tuple = tuple(
            (branch["condition"], branch["value"]) for branch in path
        )
        if path_tuple not in seen:
            seen.add(path_tuple)
            unique_paths.append(path)

    return statement, unique_paths
