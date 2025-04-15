"""
Main entry point for path condition finding and parameter tracking.
"""

from typing import Any

from tree_sitter import Node

from .parameter_tracking.parameter_tracker import (
    delete_id_key_in_conditions,
    track_parameter_values,
)
from .path_conditions.node_utils import find_statement_at_row


def find_path_conditions_with_variables(
    cfg: list[tuple[dict[str, Any], list[Any]]],
    row: int,
    root_node: Node,
    callee_name: str,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]] | None]:
    """
    Find all path conditions to a statement and track variables.

    Args:
        cfg: The control flow graph
        row: The row number of the function call
        root_node: The root node of the syntax tree
        callee_name: The name of the callee function

    Returns:
        Tuple of (statement, paths_with_variables)
    """
    # First find the statement and path conditions using existing function
    statement = find_statement_at_row(cfg, row)
    if not statement:
        return None, []

    # Then track parameter values for this statement
    paths_with_variables = track_parameter_values(
        cfg, statement, root_node, callee_name, row
    )

    # Delete the id key in conditions
    if paths_with_variables:
        delete_id_key_in_conditions(paths_with_variables)

    return statement, paths_with_variables
