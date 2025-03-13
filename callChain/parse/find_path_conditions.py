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


def find_all_paths(
    cfg: list[tuple[dict, list]], target_node_id: str
) -> list[list[tuple[str, dict, str]]]:
    """
    Find all possible execution paths that lead to the target node.

    Args:
        cfg: The control flow graph
        target_node_id: The ID of the target node

    Returns:
        A list of paths, where each path is a list of (node_id, node_info, branch_condition) tuples
    """
    node_map = build_node_map(cfg)

    # Start from the target node and work backwards
    all_paths = []

    def dfs(
        current_id: str,
        current_path: list[tuple[str, dict, str]],
        visited: set[str],
    ):
        # If we're in a cycle or node doesn't exist, stop
        if current_id in visited or current_id not in node_map:
            return

        # Mark as visited to avoid cycles
        visited.add(current_id)

        node_info, parents = node_map[current_id]

        # If we reached a node with no parents or a function definition, we found a complete path
        if not parents or node_info["type"] == "function_definition":
            # Include this node in the path
            path_entry = (current_id, node_info, "")
            full_path = current_path + [path_entry]

            # Reverse the path to get start-to-end direction and add to all paths
            all_paths.append(list(reversed(full_path)))
            visited.remove(current_id)
            return

        # Otherwise, continue DFS through all parents
        for parent_id, branch_condition in parents:
            if parent_id not in node_map:
                continue

            parent_node_info = node_map[parent_id][0]

            # Create path entry with the parent node and the branch condition
            path_entry = (current_id, node_info, branch_condition)

            # Continue DFS with the updated path
            dfs(parent_id, current_path + [path_entry], visited.copy())

        # Remove from visited for backtracking
        visited.remove(current_id)

    # Start DFS from the target node with an empty path
    dfs(target_node_id, [], set())

    return all_paths


def process_path_for_conditions(
    cfg: list[tuple[dict, list]], path: list[tuple[str, dict, str]]
) -> list[tuple[str, str]]:
    """
    Process a single path to extract all branch conditions.

    Args:
        cfg: The control flow graph
        path: A path as a list of (node_id, node_info, branch_condition) tuples

    Returns:
        A list of (branch_text, condition) tuples representing the branch conditions
    """
    node_map = build_node_map(cfg)
    conditions = []

    # Skip the first node (it's the target node itself)
    for i in range(1, len(path)):
        node_id, node_info, branch_condition = path[i]
        prev_node_id, prev_node_info, _ = path[i - 1]

        # For branch nodes, add the condition if it's a branch
        if node_info["is_branch"]:
            # Find the branch condition for the next node in the path
            for child_id, condition in [
                (p[0], p[1]) for p in node_map[node_id][1]
            ]:
                if child_id == prev_node_id:
                    if condition:  # Only add non-empty conditions
                        conditions.append((node_info["text"], condition))
                    break

    return conditions


def extract_branch_conditions(
    cfg: list[tuple[dict, list]], paths: list[list[tuple[str, dict, str]]]
) -> list[list[tuple[str, str]]]:
    """
    Extract branch conditions from all paths.

    Args:
        cfg: The control flow graph
        paths: A list of paths from find_all_paths

    Returns:
        A list of branch condition lists, one for each path
    """
    return [process_path_for_conditions(cfg, path) for path in paths]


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
            node_info = (
                node_map[child_id][0]
                if child_id in node_map
                else {"text": "unknown"}
            )

            # If the node is a branch, record the branch condition
            branch_entry = None
            if node_map[current_id][0]["is_branch"]:
                branch_entry = (
                    node_map[current_id][0]["text"],
                    branch_condition,
                )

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
    from test import CFG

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
