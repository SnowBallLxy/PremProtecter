"""
PHP Abstract Syntax Tree (AST) parser.
"""

from typing import Literal

from tree_sitter import Node, Parser
from tree_sitter_language_pack import get_parser

from .utils import NodeInfo, text


class PHP_AST:
    """PHP Abstract Syntax Tree class."""

    functions: dict[str, Node] = {}
    code: str
    language: Literal["php"]
    parser: Parser
    root_node: Node
    func_num: int

    def __init__(self, language: str, code: str) -> None:
        """Initialize PHP AST."""
        parser = get_parser(language)
        self.parser = parser
        self.code = code
        self.root_node = self.parser.parse(bytes(code, "utf8")).root_node
        # Find all function definitions
        function_nodes = self.query(
            self.root_node,
            types=["function_definition", "method_declaration"],
            nest=True,
        )
        self.functions = {}
        for node in function_nodes:
            if node.type == "function_definition":
                funcname = text(node.child_by_field_name("name"))
            else:  # method_declaration
                funcname = text(node.child_by_field_name("name"))
            self.functions[funcname] = node
        self.func_num = len(self.functions)

    def properties(self, node: Node) -> NodeInfo:
        """Get node properties."""
        node_prop = {
            "id": str(node.id),
            "type": node.type,
            "start": node.start_point,
            "end": node.end_point,
            "is_branch": False,
        }

        if (
            node.type == "function_definition"
            or node.type == "method_declaration"
        ):
            node_prop["text"] = text(node.child_by_field_name("name"))
            node_prop["id"] = str(node.id)
        elif node.type in [
            "if_statement",
            "while_statement",
            "for_statement",
            "foreach_statement",
            "switch_statement",
        ]:
            if node.type == "if_statement":
                body = node.child_by_field_name("body")
                condition = node.child_by_field_name("condition")
                node_prop["text"] = f"if ({text(condition)})"
            elif node.type == "while_statement":
                body = node.child_by_field_name("body")
                condition = node.child_by_field_name("condition")
                node_prop["text"] = f"while ({text(condition)})"
            elif node.type == "for_statement":
                body = node.child_by_field_name("body")
                node_text = "for ("
                for child in node.children:
                    if child == body:
                        break
                    node_text += text(child)
                node_prop["text"] = node_text
            elif node.type == "foreach_statement":
                body = node.child_by_field_name("body")
                collection = node.child_by_field_name("collection")
                value = node.child_by_field_name("value")
                key = node.child_by_field_name("key")
                if key:
                    node_prop["text"] = (
                        f"foreach ({text(collection)} as {text(key)} => {text(value)})"
                    )
                else:
                    node_prop["text"] = (
                        f"foreach ({text(collection)} as {text(value)})"
                    )
            elif node.type == "switch_statement":
                body = node.child_by_field_name("body")
                condition = node.child_by_field_name("condition")
                node_prop["text"] = f"switch ({text(condition)})"

            if node.type != "switch_statement":
                node_prop["is_branch"] = True
        elif node.type == "do_statement":
            condition = node.child_by_field_name("condition")
            node_prop["text"] = f"while ({text(condition)})"
            node_prop["is_branch"] = True
        elif node.type == "case_statement":
            value = node.child_by_field_name("value")
            node_prop["text"] = f"case {text(value)}:"
            node_prop["is_branch"] = True
        elif node.type == "default_statement":
            node_prop["text"] = "default:"
        elif node.type == "labeled_statement":
            label = node.child(0)
            node_prop["text"] = f"{text(label)}:"
        elif node.type == "try_statement":
            node_prop["text"] = "try" + text(node.child_by_field_name("body"))
        else:
            node_prop["text"] = text(node)

        return node_prop

    def query(
        self,
        root_node: Node,
        types: Literal["all"] | list[str] = "all",
        nest: bool = True,
    ) -> list[Node]:
        """Query specific types of nodes."""
        result = []

        def help(node):
            if types == "all" or node.type in types:
                result.append(node)
            if nest:
                for child in node.children:
                    help(child)

        help(root_node)
        return result
