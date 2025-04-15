"""
Path tracing algorithms for CFG analysis.
"""

from typing import Any

from .node_utils import build_node_children_map, build_node_map


def trace_path_to_statement(
    cfg: list[tuple[dict[str, Any], list[Any]]], target_id: str
) -> list[list[dict[str, Any]]]:
    """
    Trace all possible paths from any entry point to the target statement.

    Args:
        cfg: The control flow graph
        target_id: The ID of the target node

    Returns:
        A list of paths, where each path is a list of branch condition dictionaries
    """
    node_map = build_node_map(cfg)
    children_map = build_node_children_map(cfg)
    entry_points = [
        node_info["id"]
        for node_info, parents in cfg
        if node_info["type"] == "function_definition"
    ]

    # For storing all paths that reach the target
    all_paths = []

    def dfs(current_id: str, path: list[dict[str, Any]], visited: set[str]):
        # If we've already visited this node, skip (avoid cycles)
        if current_id in visited:
            return

        # Mark as visited
        visited.add(current_id)

        # If we reached the target, we found a path
        if current_id == target_id:
            all_paths.append(path.copy())
            visited.remove(current_id)
            return

        # Get the children of the current node
        children = children_map.get(current_id, [])

        # Continue DFS through all children
        for child_id, branch_condition in children:
            # If the node is a branch, record the branch condition
            branch_entry = None
            if node_map[current_id][0]["is_branch"]:
                branch_entry = {
                    "id": node_map[current_id][0]["id"],
                    "condition": node_map[current_id][0]["text"],
                    "value": branch_condition,
                }

            # Add to path if it's a branch condition
            new_path = path.copy()
            if branch_entry:
                new_path.append(branch_entry)

            # Continue DFS
            dfs(child_id, new_path, visited.copy())

        # Remove from visited for backtracking
        visited.remove(current_id)

    # Start DFS from all entry points
    for entry_id in entry_points:
        dfs(entry_id, [], set())

    return all_paths
