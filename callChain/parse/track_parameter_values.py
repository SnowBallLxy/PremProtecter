from CFG.cfg_builder import PHP_CFG
from tree_sitter import Node, Query
from tree_sitter_language_pack import get_language

from .find_path_conditions import (
    build_node_map,
    find_statement_at_row,
    trace_path_to_statement,
)


# Helper function to find all variable names in a node recursively
def find_all_variable_names(node: Node) -> list[str]:
    """Recursively find all variable names in a node and its children."""
    variable_names = []

    # Check if this node is a variable_name node
    if node.type == "variable_name":
        # Extract the name part (second child)
        if node.child_count > 1:
            name_node = node.child(1)  # The name part after the $
            if name_node and name_node.type == "name":
                variable_names.append(f"${name_node.text.decode('utf8')}")

    # Recursively check all children
    for i in range(node.child_count):
        child = node.child(i)
        if child.is_named:  # Skip unnamed nodes like punctuation
            variable_names.extend(find_all_variable_names(child))

    return variable_names


def extract_callee_node(node: Node, callee_name: str) -> Node:
    find_query_str = """
        ;; Regular function calls
        (function_call_expression
        function: [
            (qualified_name (name) @call.function)
            (name) @call.function
            (variable_name (name)) @call.function
        ]) @reference.call

        ;; Static method calls (Class::method())
        (scoped_call_expression
        scope: (_) @call.scope
        name: (name) @call.function) @reference.call

        ;; Method calls ($object->method())
        (member_call_expression
        object: (_) @call.object
        name: (name) @call.function) @reference.call

        """
    PHP_LANGUAGE = get_language("php")
    find_query: Query = PHP_LANGUAGE.query(find_query_str)
    captures = find_query.captures(node)

    # Check if the captures contain the function call
    if not captures:
        return None

    target_func_call_node = None
    for capture_node in captures["reference.call"]:
        if capture_node.type == "function_call_expression":
            func_name_node = capture_node.child_by_field_name("function")
        elif capture_node.type in [
            "member_call_expression",
            "scoped_call_expression",
        ]:
            func_name_node = capture_node.child(2)

        if func_name_node and func_name_node.text.decode("utf8") == callee_name:
            target_func_call_node = capture_node
            break

    return target_func_call_node


def extract_callee_args_and_variables(
    node: Node, callee_name: str
) -> list[dict] | None:
    """Extract arguments and variable names from a function call node."""

    callee_node = extract_callee_node(node, callee_name)

    # TODO: 有些为 None: logError($e->getMessage()) 就提取到的为 None
    if callee_node is None:
        return None

    extracted_args = []
    args_list_node = callee_node.child_by_field_name("arguments")

    if args_list_node:
        for argument_node in args_list_node.children:
            if argument_node.type == "argument":
                arg_expression_node = argument_node.children[-1]
                arg_text = arg_expression_node.text.decode("utf8")

                var_names = find_all_variable_names(arg_expression_node)

                extracted_args.append(
                    {"argument_text": arg_text, "variable_names": var_names}
                )
    if len(extracted_args) == 1 and extracted_args[0]["variable_names"] == []:
        return None

    return extracted_args


# TODO: 每次运行时，都会重新构建语法树，所以 CFG 中存储的 id 与新构建的语法树的 id 不一致
def find_node_by_id(root_node, target_id):
    """
    在语法树中找到指定 ID 的节点

    Args:
        root_node: 树的根节点
        target_id: 要查找的节点 ID

    Returns:
        找到的节点，如果未找到则返回 None
    """
    if root_node.id == target_id:
        return root_node

    cursor = root_node.walk()

    # 遍历语法树
    if cursor.goto_first_child():
        while True:
            # 检查当前节点
            current_node = cursor.node
            if current_node.id == target_id:
                return current_node

            # 递归检查子节点
            found_in_children = find_node_by_id(current_node, target_id)
            if found_in_children:
                return found_in_children

            # 移动到下一个兄弟节点
            if not cursor.goto_next_sibling():
                break

    return None


def get_nodes_before_line(cfg, target_line):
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
    if node.type == "assignment_expression":
        return True

    if node.type == "expression_statement":
        if node.child_count == 0:
            return False
        child = node.children[0]
        return child.type == "assignment_expression"

    return False


def get_nodes_in_path(cfg, path, call_line):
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
        if node.start_point.row >= line:
            return

        if node.type == "expression_statement":
            statements.append(node)

        for child in node.children:
            traverse(child)

    traverse(node)
    return sorted(statements, key=lambda x: x.start_point.row)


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
        if node.type == "expression_statement" and node.start_point.row < line:
            statements.append(node)
            return statements

    for child in node.children:
        if (
            child.type == "expression_statement"
            and child.start_point.row < line
        ):
            statements.append(child)

    return sorted(statements, key=lambda x: x.start_point.row)


def update_path_info(
    root_node: Node, paths: list[dict], parameters: list[str], row: int
):
    """
    Update the path information with variable assignments.
    """

    for path in paths:
        for branch_info in path:
            # only process if condition which value is True
            if branch_info["value"] == "False":
                continue

            branch_info["variables"] = {}
            for parameter in parameters:
                branch_info["variables"][parameter] = []

            # get node by id
            node = find_node_by_id(root_node, int(branch_info["id"]))
            if not node:
                print(f"\nNode not found: {branch_info['id']}\n")
                continue

            # get all variable assignments in this node body
            body_statement = node.child_by_field_name("body")
            variable_assignments = get_expression_statements_before_line(
                body_statement, row
            )
            if not variable_assignments:
                continue

            print(f"\nbody_statement: {body_statement.text.decode('utf8')}")
            print(f"Variable assignments: {variable_assignments}\n")

            # get variable names
            for variable_assignment in variable_assignments:
                variable_name = find_all_variable_names(variable_assignment)[0]
                if variable_name in parameters:
                    branch_info["variables"][variable_name].append(
                        {
                            "line": variable_assignment.start_point.row,
                            "text": variable_assignment.text.decode("utf8"),
                        }
                    )


def track_parameter_values(cfg, call_statement, root_node, callee_name, row):
    """
    Track parameter values for a function call.

    Args:
        cfg: The control flow graph
        call_statement: The function call statement node
        root_node: The root node of the syntax tree
    Returns:
        Dictionary mapping parameter names to their assignment histories
    """
    # Extract parameter names from the function call
    callee_node_id = int(call_statement["id"])
    callee_node = find_node_by_id(root_node, callee_node_id)

    # Get all paths to the function call
    call_id = call_statement["id"]
    all_paths = trace_path_to_statement(cfg, call_id)
    # print(f"Found {len(all_paths)} possible execution paths:")

    # 如果 callee 的参数为空，则直接返回 paths
    # Note: [] != None
    extracted_args = extract_callee_args_and_variables(callee_node, callee_name)
    if extracted_args is None:
        if not all_paths:
            return None
        else:
            result_paths = []
            for path in all_paths:
                path_info = {"conditions": path, "variables": {}}
                result_paths.append(path_info)
            return result_paths

    parameters = [
        arg["variable_names"][0]
        for arg in extracted_args
        if arg["variable_names"]
    ]

    # Update path information with variable assignments
    update_path_info(root_node, all_paths, parameters, row)

    result_paths = []
    # For each path to the function call
    for path in all_paths:
        path_info = {"conditions": path, "variables": {}}

        # Initialize tracking for each parameter
        for param in parameters:
            path_info["variables"][param] = []

        # Get all nodes that could be executed along this path
        nodes_in_path = get_nodes_in_path(
            cfg, path, call_statement["start"].row
        )

        # Scan through nodes looking for assignments to parameters
        for node_info in nodes_in_path:
            node_id = int(node_info["id"])
            node = find_node_by_id(root_node, node_id)

            if is_included_assignment_expression(node):
                # Extract the variable being assigned from the expression statement
                var_name = find_all_variable_names(node.children[0])[0]

                # If this variable is a parameter we're tracking
                if var_name in parameters:
                    # Add to the history (just store the text and line number, not the redundant value)
                    path_info["variables"][var_name].append(
                        {
                            "line": node_info["start"].row,
                            "text": node_info["text"],
                        }
                    )

        result_paths.append(path_info)

    return result_paths


def delete_id_key_in_conditions(paths_with_variables: list[dict]):
    for path in paths_with_variables:
        for condition in path["conditions"]:
            if "id" in condition:
                del condition["id"]


def find_path_conditions_with_variables(cfg, row, root_node, callee_name):
    """
    Find all path conditions to a statement and track variables.

    Args:
        cfg: The control flow graph
        row: The row number of the function call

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


def main():
    PHP_CODE = """
    <?php
        function test($n) {
            if ($n <= 1) {
                return $n;
            }
            
            $a = 0;
            $b = 1;
            
            for ($i = 2; $i <= $n; $i++) {
                $temp = $a + $b;
                if ($temp % 5 == 0) {
                    continue;
                }
                else if ($temp %2 == 0) {
                    $temp = $temp * 2;
                    if ($temp > 100) {
                        $temp = $temp * 3;
                    }
                    testSwitch($temp);
                }
                else if ($temp > 100) {
                    break;
                }
                else {
                    $temp = $temp * 3;
                }
                $a = $b;
                $b = $temp;
                testSwitch($temp);
            }
            
            return $b;
        }
    ?>
    """

    code_cfg = PHP_CFG("php", PHP_CODE)
    code_root_node = code_cfg.root_node
    cfgs = code_cfg.construct_cfg()

    # Get the CFG for the function
    cfg = cfgs["test"]
    print(f"cfg: {cfg}")

    # print node map
    print(f"\nNode map: {build_node_map(cfg)}\n")

    row = 20

    statement, paths_with_variables = find_path_conditions_with_variables(
        cfg, row, code_root_node, "testSwitch"
    )

    print(f"\nStatement: {statement}\n")
    print(f"\nPaths with variables: {paths_with_variables}\n")

    if statement:
        print(f"Found function call: {statement['text']}")
        print(f"Node type: {statement['type']}")
        print(
            f"Node range: {statement['start'].row}:{statement['start'].column} - {statement['end'].row}:{statement['end'].column}"
        )

        if not paths_with_variables:
            print("\nNo execution paths found")
        else:
            print(
                f"\nFound {len(paths_with_variables)} possible execution paths:"
            )

            for i, path in enumerate(paths_with_variables, 1):
                print(f"\nPath {i}:")

                # Print conditions for this path
                if not path["conditions"]:
                    print("  (No branch conditions - direct execution)")
                else:
                    print("  Conditions:")
                    for branch_info in path["conditions"]:
                        branch_text = branch_info["condition"]
                        condition = branch_info["value"]
                        print(f"    - {branch_text} : {condition}")

                # Print variable assignments for this path
                print("  Variables:")
                for var_name, assignments in path["variables"].items():
                    print(f"    {var_name}:")
                    if not assignments:
                        print("      (No assignments found)")
                    else:
                        for assignment in assignments:
                            # Display only the text of the assignment without repeating the value
                            print(
                                f"      Line {assignment['line']}: {assignment['text']}"
                            )

    else:
        print(f"No statement found at row {row}")


if __name__ == "__main__":
    main()
