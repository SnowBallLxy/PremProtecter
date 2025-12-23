"""
Main parameter tracking module.
"""

from typing import Any

from tree_sitter import Node

from ..path_conditions.path_tracer import trace_path_to_statement
from .node_analyzer import (
    find_node_by_id,
    get_expression_statements_before_line,
    get_nodes_in_path,
    is_included_assignment_expression,
)
from .variable_finder import (
    extract_callee_args_and_variables,
    find_all_variable_names,
)


def track_parameter_values(
    cfg: list[tuple[dict[str, Any], list[Any]]],
    call_statement: dict[str, Any],
    root_node: Node,
    callee_name: str,
    row: int,
) -> list[dict[str, Any]] | None:
    """
    Track parameter values for a function call.

    Args:
        cfg: The control flow graph
        call_statement: The function call statement node
        root_node: The root node of the syntax tree
        callee_name: The name of the callee function
        row: The row number of the function call

    Returns:
        A list of paths with variable assignments, or None if not found
    """
    # Extract parameter names from the function call
    callee_node_id = call_statement["id"]
    callee_node = find_node_by_id(root_node, int(callee_node_id))

    # Get all paths to the function call
    all_paths = trace_path_to_statement(cfg, callee_node_id)

    # If callee's arguments are empty, return paths without variable tracking
    extracted_args = extract_callee_args_and_variables(callee_node, callee_name)
    if extracted_args is None:
        if not all_paths:
            return None
        else:
            result_paths = []
            for path in all_paths:
                path_info = {"conditions": path, "assign_stmts": {}}
                result_paths.append(path_info)
            return result_paths

    # Extract parameter names from arguments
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
        path_info = {"conditions": path, "assign_stmts": {}}

        # Initialize tracking for each parameter
        for param in parameters:
            path_info["assign_stmts"][param] = []

        # Get all nodes that could be executed along this path
        nodes_in_path = get_nodes_in_path(
            cfg, path, call_statement["start"].row
        )
        for param in parameters:
            nodes_list = []

            for node_info in nodes_in_path:
                node_id = int(node_info["id"])
                node = find_node_by_id(root_node, node_id)
                if is_included_assignment_expression(node):
                    # Extract the variable being assigned from the expression statement
                    var_names = find_all_variable_names(node.children[0])
                    if var_names and var_names[0] == param:
                        # Add to the history (just store the text and line number, not the redundant value)
                        nodes_list.append(
                            {
                                "line": node_info["start"].row,
                                "text": node_info["text"],
                            }
                        )

            path_info["assign_stmts"][param] = nodes_list

        # Scan through nodes looking for assignments to parameters
        # for node_info in nodes_in_path:
        #     node_id = int(node_info["id"])
        #     node = find_node_by_id(root_node, node_id)

        #     if is_included_assignment_expression(node):
        #         # Extract the variable being assigned from the expression statement
        #         var_name = find_all_variable_names(node.children[0])[0]

        #         # If this variable is a parameter we're tracking
        #         if var_name in parameters:
        #             # Add to the history (just store the text and line number, not the redundant value)
        #             path_info["variables"][var_name].append(
        #                 {
        #                     "line": node_info["start"].row,
        #                     "text": node_info["text"],
        #                 }
        #             )

        result_paths.append(path_info)

    return result_paths


def update_path_info(
    root_node: Node,
    paths: list[dict[str, Any]],
    parameters: list[str],
    row: int,
) -> None:
    """
    Update the path information with variable assignments.

    Args:
        root_node: The root node of the syntax tree
        paths: The paths to update
        parameters: The parameters to track
        row: The row number of the function call
    """
    for path in paths:
        for branch_info in path:
            # only process if condition which value is True
            #!Note: the case branch is not processed because the value is empty: {'condition': "case 'login-as':", 'value': ''}
            if branch_info["value"] != "True":
                continue

            branch_info["assign_stmts"] = {}
            for parameter in parameters:
                branch_info["assign_stmts"][parameter] = []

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

            # get variable names
            for variable_assignment in variable_assignments:
                variable_names = find_all_variable_names(variable_assignment)
                if variable_names:
                    variable_name = variable_names[0]
                    if variable_name in parameters:
                        branch_info["assign_stmts"][variable_name].append(
                            {
                                "line": variable_assignment.start_point.row,
                                "text": variable_assignment.text.decode("utf8"),
                            }
                        )


def delete_id_key_in_conditions(
    paths_with_variables: list[dict[str, Any]],
) -> None:
    """
    Delete the id key in conditions to clean up the output.

    Args:
        paths_with_variables: The paths with variables to clean up
    """
    for path in paths_with_variables:
        for condition in path["conditions"]:
            if "id" in condition:
                del condition["id"]
