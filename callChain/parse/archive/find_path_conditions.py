from collections import defaultdict


def find_statement_at_row(
    cfg: list[tuple[dict, list]], row: int
) -> dict | None:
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
    cfg: list[tuple[dict, list]],
) -> dict[str, tuple[dict, list]]:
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
    cfg: list[tuple[dict, list]],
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


def trace_path_to_statement(
    cfg: list[tuple[dict, list]], target_id: str
) -> list[list[tuple[str, str]]]:
    """
    Trace all possible paths from any entry point to the target statement.

    Args:
        cfg: The control flow graph
        target_id: The ID of the target node

    Returns:
        A list of paths, where each path is a list of (node_id, branch_condition) tuples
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

    def dfs(current_id: str, path: list[tuple[str, str]], visited: set[str]):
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
                # branch_entry = (
                #     node_map[current_id][0]["text"],
                #     branch_condition,
                # )
                branch_entry = {
                    "id": node_map[current_id][0]["id"],
                    "condition": node_map[current_id][0]["text"],
                    "value": branch_condition,
                    # "start": node_map[current_id][0]["start"].row,
                    # "end": node_map[current_id][0]["end"].row,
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


def find_path_conditions(
    cfg: list[tuple[dict, list]], row: int
) -> tuple[dict | None, list[list[tuple[str, str]]]]:
    """
    Find the statement at the specified row and all branch conditions that lead to it.

    Args:
        cfg: The control flow graph
        row: The row number to find

    Returns:
        A tuple of (statement_node, path_conditions) where path_conditions is a list of paths,
        and each path is a list of (branch_text, condition) tuples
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
        path_tuple = tuple((branch, cond) for branch, cond in path)
        if path_tuple not in seen:
            seen.add(path_tuple)
            unique_paths.append(path)

    return statement, unique_paths


def main():
    """
    Example usage with the given CFG
    """
    from example.output_cfg_example import CFG

    # Get the row to analyze from user input
    try:
        row = int(input("Enter the row number to analyze: "))
    except ValueError:
        row = 22  # Default to row 22 if invalid input

    statement, all_path_conditions = find_path_conditions(CFG, row)

    if statement:
        print(f"\nStatement at row {row}: {statement['text']}")
        print(f"Node type: {statement['type']}")
        print(
            f"Node range: {statement['start'].row}:{statement['start'].column} - {statement['end'].row}:{statement['end'].column}"
        )

        if not all_path_conditions:
            print(
                "\nNo specific path conditions found (statement is always executed or not reachable)"
            )
        else:
            print(
                f"\nFound {len(all_path_conditions)} possible execution paths:"
            )

            for i, path in enumerate(all_path_conditions, 1):
                print(f"\nPath {i}:")
                if not path:
                    print("  (No branch conditions - direct execution)")
                else:
                    for branch_text, condition in path:
                        print(f"  - {branch_text} : {condition}")
    else:
        print(f"No statement found at row {row}")


if __name__ == "__main__":
    main()
