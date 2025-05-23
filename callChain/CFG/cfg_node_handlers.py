"""
Handlers for different PHP node types in CFG generation.
"""

from tree_sitter import Node

from .utils import CFG_GRAPH, Nodes, get_break_continue_node, get_edge, text


class NodeHandlers:
    """Handlers for different PHP node types in CFG generation."""

    def __init__(self, properties_func, labeled_nodes):
        """Initialize node handlers with properties function."""
        self.properties = properties_func
        self.labeled_nodes = labeled_nodes

    def _get_expression_exit_type(self, node: Node) -> str | None:
        """
        Checks if an expression_statement node represents a terminal action
        (e.g., die(), wp_die(), throw).
        Returns the exit type as a string if it is, otherwise None.
        """
        if node.type != "expression_statement" or node.named_child_count == 0:
            return None

        expression_child = node.named_children[0]
        exit_type = None

        if expression_child.type == "throw_expression":
            exit_type = "throw"
        else:
            function_node = None
            if expression_child.type == "function_call_expression":
                function_node = expression_child.child_by_field_name("function")
            elif expression_child.type in (
                "member_call_expression",
                "scoped_call_expression",
            ):
                # For $this->die() or Class::die()
                function_node = expression_child.child_by_field_name("name")

            if function_node:
                func_name = text(function_node)
                if func_name in ["die", "wp_die"]:
                    exit_type = func_name  # Use function name as type
        return exit_type

    def _find_early_exits_in_ast_node(
        self, node: Node | None
    ) -> list[dict[str, str | int]]:
        """
        Recursively find all early exit statement types (return, break, continue, exit, die)
        and their line numbers within the given AST node.
        Returns a list of dictionaries, e.g., [{'type': 'return', 'line': 10}, ...].
        """
        if not node:
            return []

        # Stores tuples of (exit_type, line_number) to ensure uniqueness
        exit_infos_found = set()

        early_exit_node_types = {
            "return_statement",
            "break_statement",
            "continue_statement",
            "exit_statement",
        }

        nodes_to_check = [node]
        visited_nodes = set()

        while nodes_to_check:
            current_node = nodes_to_check.pop(0)

            if current_node.id in visited_nodes:
                continue
            visited_nodes.add(current_node.id)

            exit_type = None
            line_number = current_node.start_point.row

            if current_node.type in early_exit_node_types:
                exit_type = current_node.type.replace("_statement", "")
            elif current_node.type == "expression_statement":
                exit_type = self._get_expression_exit_type(current_node)

            if exit_type:
                exit_infos_found.add((exit_type, line_number))

            # Recursively check children for control flow structures or blocks, skip try_statement(throw, catch, finally)
            if current_node.type in [
                "compound_statement",
                "while_statement",
                "for_statement",
                "foreach_statement",
                "do_statement",
            ]:
                for child in current_node.named_children:
                    nodes_to_check.append(child)
            elif current_node.type == "if_statement":
                # For nested if statements, we consider exits from either branch
                # as an exit from this point.
                consequence_node = current_node.child_by_field_name("body")
                if consequence_node:
                    nodes_to_check.append(consequence_node)

                alternative_node = current_node.child_by_field_name(
                    "alternative"
                )
                if alternative_node:  # else or elseif
                    # 'alternative' can be 'else_clause' or another 'if_statement' (for elseif)
                    # 'else_clause' has a 'body' child.
                    # 'if_statement' (elseif) will be handled by its own iteration.
                    nodes_to_check.append(alternative_node)
            elif current_node.type == "else_clause":  # else { ... }
                body_node = current_node.child_by_field_name("body")
                if body_node:
                    nodes_to_check.append(body_node)
            elif current_node.type == "switch_statement":
                body_node = current_node.child_by_field_name("body")
                if body_node:  # switch_body
                    for case_or_default_node in body_node.named_children:
                        for stmt_node in case_or_default_node.named_children:
                            # Avoid adding the condition/value nodes of case/default
                            if stmt_node.type not in [
                                "case_condition",
                                "name",
                                "value",
                            ]:
                                nodes_to_check.append(stmt_node)

        return sorted(
            [{"type": t, "line": l} for t, l in exit_infos_found],
            key=lambda x: x["line"],
        )

    def handle_function_definition(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle function_definition node."""
        CFG = []
        func_node_info = self.properties(node)
        CFG.append((func_node_info, []))

        # Process function body
        body = node.child_by_field_name("body")
        body_CFG, _ = self.handle_node(
            body, [(func_node_info, "")], current_loop_id=None
        )
        CFG.extend(body_CFG)

        return CFG, []

    def handle_compound_statement(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle compound_statement node."""
        CFG = []
        for child in node.children:
            # Skip braces in compound_statement
            if child.type == "{" or child.type == "}":
                continue
            cfg, out_nodes = self.handle_node(child, in_nodes, current_loop_id)
            CFG.extend(cfg)
            in_nodes = out_nodes
        return CFG, in_nodes

    def handle_if_statement(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle if_statement node."""
        CFG = []
        # Add if condition part
        edge = get_edge(in_nodes)
        node_info = self.properties(node)

        # Analyze early exits
        consequence_node = node.child_by_field_name("body")
        exits_on_true = self._find_early_exits_in_ast_node(consequence_node)

        alternative_node = node.child_by_field_name("alternative")
        exits_on_false = []
        if alternative_node:
            # alternative_node could be an 'else_clause' or another 'if_statement' (for elseif)
            # If it's an 'else_clause', its body needs to be checked.
            # If it's an 'if_statement' (elseif), _find_early_exits_in_ast_node will handle its branches.
            exits_on_false = self._find_early_exits_in_ast_node(
                alternative_node
            )

        node_info["early_exit_info"] = {
            "on_true": exits_on_true,
            "on_false": exits_on_false,
        }

        CFG.append((node_info, edge))

        # Process the body
        body = node.child_by_field_name("body")
        cfg, out_nodes = self.handle_node(
            body, [(node_info, "True")], current_loop_id
        )
        CFG.extend(cfg)

        # Process else or else if
        alternative = node.child_by_field_name("alternative")
        if alternative:
            cfg, al_out_nodes = self.handle_node(
                alternative, [(node_info, "False")], current_loop_id
            )
            CFG.extend(cfg)
            return CFG, out_nodes + al_out_nodes
        else:  # Only if
            return CFG, out_nodes + [(node_info, "False")]

    def handle_else_clause(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle else_clause or else_if_clause node."""
        body = node.child_by_field_name("body")
        return self.handle_node(body, in_nodes, current_loop_id)

    def handle_loop_statement(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle loop statements (while, for, foreach)."""
        CFG = []
        # Add loop condition node
        edge = get_edge(in_nodes)
        node_info = self.properties(node)
        CFG.append((node_info, edge))

        loop_id_for_body = node_info["id"]

        # Process loop body
        body = node.child_by_field_name("body")
        cfg, out_nodes = self.handle_node(
            body, [(node_info, "True")], current_loop_id=loop_id_for_body
        )
        CFG.extend(cfg)

        # Connect body's out nodes back to loop condition
        for out_node in out_nodes:
            out_node_info, label = out_node
            out_node_id = out_node_info["id"]
            CFG.append((node_info, [(out_node_id, label)]))

        # Find break and continue nodes
        break_nodes, continue_nodes = get_break_continue_node(node)

        # Loop's out nodes: condition False or break
        out_nodes = [(node_info, "False")]
        for break_node in break_nodes:
            out_nodes.append((self.properties(break_node), ""))

        # Connect continue nodes to loop condition
        for continue_node in continue_nodes:
            CFG.append((node_info, [(str(continue_node.id), "")]))

        return CFG, out_nodes

    def handle_do_statement(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle do_statement node."""
        CFG = []
        edge = get_edge(in_nodes)
        node_info = self.properties(node)

        loop_id_for_body = node_info["id"]

        # Get loop body
        body = node.child_by_field_name("body")

        # Get first node in body or use node_info if body is empty
        first_node = (
            self.properties(body.children[1])
            if body.child_count > 2
            else node_info
        )
        CFG.append((first_node, edge))
        # Connect condition node to body start
        CFG.append((first_node, [(node_info["id"], "True")]))

        # Process body's CFG with empty in_nodes as we've already handled them
        cfg, out_nodes = self.handle_node(
            body, [], current_loop_id=loop_id_for_body
        )
        CFG.extend(cfg)

        # Connect body's out nodes to condition
        edge = get_edge(out_nodes)
        CFG.append((node_info, edge))

        # Loop's out nodes: condition False or break
        out_nodes = [(node_info, "False")]
        break_nodes, continue_nodes = get_break_continue_node(node)

        for break_node in break_nodes:
            out_nodes.append((self.properties(break_node), ""))

        # Continue nodes jump to condition
        for continue_node in continue_nodes:
            CFG.append((node_info, [(str(continue_node.id), "")]))

        return CFG, out_nodes

    def handle_switch_statement(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle switch_statement node."""
        CFG = []
        all_out_nodes = []

        # Add switch node
        edge = get_edge(in_nodes)
        switch_node_info = self.properties(node)
        CFG.append((switch_node_info, edge))

        # Get switch body
        body = node.child_by_field_name("body")
        # First case's in_nodes
        in_nodes = [(switch_node_info, "")]
        # Process cases
        for case_node in body.children[1:-1]:
            if case_node.type == "comment":
                continue  # Skip comments
            if case_node.children[0].type == "case":  # If case
                index = 3
                case_name = text(case_node.child_by_field_name("value"))
            else:
                index = 2
                case_name = "default"

            case_node_info = self.properties(case_node)

            # Case in_edges come from switch or previous case
            for i in range(len(in_nodes)):
                if in_nodes[i][0] == switch_node_info:
                    # If in_node is switch to case edge, change label to case_name
                    in_nodes[i] = (
                        switch_node_info,
                        case_name,
                    )
            # Add case statement CFG
            edge = get_edge(in_nodes)
            CFG.append((case_node_info, edge))

            # Process case body, first statement's in_node is case_node
            in_nodes = [(case_node_info, "")]
            out_nodes = []
            #! note: If the `break` in a `case` is actually meant for a `switch`, it will still be misassociated with the ID of the outer loop. This is to minimize the current modifications.
            for child in case_node.children[index:]:
                cfg, out_nodes = self.handle_node(
                    child, in_nodes, current_loop_id
                )  # Pass current_loop_id
                CFG.extend(cfg)
                in_nodes = out_nodes

            # Get break nodes
            break_nodes, _ = get_break_continue_node(case_node)
            if break_nodes:
                for break_node in break_nodes:
                    all_out_nodes.append((self.properties(break_node), ""))

            # Next case's in_nodes are switch node + current case's out_nodes
            in_nodes = [(switch_node_info, "")] + out_nodes

        # Return all break nodes + last case's out_nodes
        return CFG, all_out_nodes + out_nodes

    def handle_goto_statement(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle goto_statement node."""
        CFG = []
        edge = get_edge(in_nodes)
        node_info = self.properties(node)
        CFG.append((node_info, edge))

        # Process goto label
        label_node = node.child(1)
        label_name = text(label_node)
        if label_name in self.labeled_nodes:
            label_node_info = self.labeled_nodes[label_name]
            CFG.append((label_node_info, [(node_info["id"], "")]))

        return CFG, []

    def handle_terminal_statement(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle return, break, continue, exit statements."""
        CFG = []
        edge = get_edge(in_nodes)
        node_info = self.properties(node)

        if node.type == "continue_statement":
            if current_loop_id:
                node_info["target_loop_id"] = current_loop_id
        elif node.type == "break_statement":
            if current_loop_id:  # Simplified: does not check for switch context
                node_info["target_loop_id"] = current_loop_id

        CFG.append((node_info, edge))

        return CFG, []

    # TODO: 无法正确处理 throw 语句，因为 try 块中抛出异常后的代码不会被执行，控制流直接跳转到匹配的    catch 块。目前的做法是 throw 直接拼接到 exit，但是 try 整体会连接各个 catch 块。
    def handle_try_statement(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle try_statement node."""
        CFG = []

        # Add try node
        edge = get_edge(in_nodes)
        try_node_info = self.properties(node)
        CFG.append((try_node_info, edge))

        # Process try block
        try_body = node.child_by_field_name("body")
        try_cfg, try_out_nodes = self.handle_node(
            try_body, [(try_node_info, "")], current_loop_id
        )
        CFG.extend(try_cfg)

        # Find return statements in try block
        try_return_nodes = []
        for cfg_node, _ in try_cfg:
            if cfg_node["type"] == "return_statement":
                try_return_nodes.append((cfg_node, ""))

        # Add return nodes as out nodes if try_out_nodes is empty
        if not try_out_nodes and try_return_nodes:
            try_out_nodes = try_return_nodes

        # Find catch and finally blocks
        catch_nodes = []
        finally_node = None

        for child in node.children:
            if child.type == "catch_clause":
                catch_nodes.append(child)
            elif child.type == "finally_clause":
                finally_node = child

        # Nodes to connect to finally
        nodes_to_finally = []
        if try_out_nodes:
            nodes_to_finally.extend(try_out_nodes)

        # Process each catch block
        for catch_node in catch_nodes:
            catch_node_info = self.properties(catch_node)

            # Catch's in edge is from try (through exception)
            CFG.append((catch_node_info, [(try_node_info["id"], "Exception")]))

            # Process catch body
            catch_body = catch_node.child_by_field_name("body")
            catch_cfg, catch_body_out = self.handle_node(
                catch_body, [(catch_node_info, "")], current_loop_id
            )
            CFG.extend(catch_cfg)

            # Find return statements in catch block
            catch_return_nodes = []
            for cfg_node, _ in catch_cfg:
                if cfg_node["type"] == "return_statement":
                    catch_return_nodes.append((cfg_node, ""))

            # Add return nodes as out nodes if catch_body_out is empty
            if not catch_body_out and catch_return_nodes:
                catch_body_out = catch_return_nodes

            # Add catch's out nodes to nodes_to_finally
            if catch_body_out:
                nodes_to_finally.extend(catch_body_out)

        # All possible out nodes
        all_out_nodes = []

        # Process finally block
        if finally_node:
            finally_node_info = self.properties(finally_node)

            # Finally's in edges from all nodes_to_finally
            finally_in_edges = []
            for out_node in nodes_to_finally:
                finally_in_edges.append((out_node[0]["id"], ""))

            CFG.append((finally_node_info, finally_in_edges))

            # Process finally body
            finally_body = finally_node.child_by_field_name("body")
            finally_cfg, finally_out = self.handle_node(
                finally_body, [(finally_node_info, "")], current_loop_id
            )
            CFG.extend(finally_cfg)

            # If any node has return, final out nodes is empty
            if any(
                node[0]["type"] == "return_statement"
                for node in nodes_to_finally
            ):
                all_out_nodes = []
            else:
                # Otherwise, finally's out nodes are try/catch's out nodes
                all_out_nodes = finally_out
        else:
            # If no finally block, try and catch out nodes are try statement's out nodes
            all_out_nodes = nodes_to_finally

        return CFG, all_out_nodes

    def handle_default(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Handle default case for regular statements."""
        CFG = []
        edge = get_edge(in_nodes)
        node_info = self.properties(node)
        CFG.append((node_info, edge))

        out_nodes = [(node_info, "")]
        return CFG, out_nodes

    def handle_node(
        self, node: Node, in_nodes: Nodes, current_loop_id: str | None = None
    ) -> tuple[CFG_GRAPH, Nodes]:
        """Process node based on its type and return CFG and out nodes."""
        # Handle empty node
        if node.child_count == 0:
            return [], in_nodes

        # Determine handler based on node type
        if node.type == "function_definition":
            return self.handle_function_definition(
                node, in_nodes, current_loop_id
            )
        elif node.type == "compound_statement":
            return self.handle_compound_statement(
                node, in_nodes, current_loop_id
            )
        elif node.type == "if_statement":
            return self.handle_if_statement(node, in_nodes, current_loop_id)
        elif node.type in ["else_if_clause", "else_clause"]:
            return self.handle_else_clause(node, in_nodes, current_loop_id)
        elif node.type in [
            "while_statement",
            "for_statement",
            "foreach_statement",
        ]:
            return self.handle_loop_statement(node, in_nodes, current_loop_id)
        elif node.type == "do_statement":
            return self.handle_do_statement(node, in_nodes, current_loop_id)
        elif node.type == "switch_statement":
            return self.handle_switch_statement(node, in_nodes, current_loop_id)
        elif node.type == "goto_statement":
            return self.handle_goto_statement(node, in_nodes, current_loop_id)
        elif node.type == "expression_statement":
            # If it's a terminal expression like die(), wp_die(), throw
            # We might want to update node_info with this exit_type if it's useful later
            # For now, just treat it as a terminal statement.
            exit_type = self._get_expression_exit_type(node)
            if exit_type:
                return self.handle_terminal_statement(
                    node, in_nodes, current_loop_id
                )
            else:
                # This is a normal expression statement, pass to default handler
                return self.handle_default(node, in_nodes, current_loop_id)
        elif node.type in [
            "return_statement",
            "break_statement",
            "continue_statement",
            "exit_statement",
        ]:
            return self.handle_terminal_statement(
                node, in_nodes, current_loop_id
            )
        elif node.type == "try_statement":
            return self.handle_try_statement(node, in_nodes, current_loop_id)
        # TODO: 可能会匹配到其他需要特殊处理的 statement
        elif node.type not in ["case_statement"]:
            return self.handle_default(node, in_nodes, current_loop_id)

        return (
            [],
            in_nodes,
        )  # Default fall-through if no handler matches or node is unhandled
