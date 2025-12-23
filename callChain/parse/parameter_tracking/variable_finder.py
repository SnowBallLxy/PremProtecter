"""
Variable extraction utilities for parameter tracking.
"""

from typing import Any

from tree_sitter import Node, Query, QueryCursor
from tree_sitter_language_pack import get_language


def find_all_variable_names(node: Node) -> list[str]:
    """
    Recursively find all variable names in a node and its children.

    Args:
        node: The node to search in

    Returns:
        A list of variable names found
    """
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
    find_query: Query = Query(PHP_LANGUAGE, find_query_str)
    cursor = QueryCursor(find_query)
    captures = cursor.captures(node)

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
) -> list[dict[str, Any]] | None:
    """
    Extract arguments and variable names from a function call node.

    Args:
        node: The node to search in
        callee_name: The name of the callee function

    Returns:
        A list of dictionaries containing argument information, or None if not found
    """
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
