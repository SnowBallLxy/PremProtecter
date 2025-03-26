import os
from typing import Literal

import igraph as ig
from graphviz import Digraph
from tree_sitter import Node, Parser
from tree_sitter_language_pack import get_parser

# 定义类型别名，使代码更易读
NodeInfo = dict[str, str | int | bool | list[tuple[int, int]]]
Edges = list[tuple[str, str]]
Nodes = list[tuple[NodeInfo, str]]
CFG_GRAPH = list[tuple[NodeInfo, Edges]]
Graph = ig.Graph


def text(node: Node) -> str:
    """获取节点的文本内容"""
    if node is None:
        return ""
    return node.text.decode("utf8")


def get_break_continue_node(node: Node) -> tuple[list[Node], list[Node]]:
    """找到 node 节点循环中的所有 break 和 continue 节点并返回"""
    break_nodes, continue_nodes = [], []
    for child in node.children:
        if child.type == "break_statement":
            break_nodes.append(child)
        elif child.type == "continue_statement":
            continue_nodes.append(child)
        # PHP 中的循环结构
        elif child.type not in [
            "for_statement",
            "foreach_statement",
            "while_statement",
            "do_statement",
            "switch_statement",
        ]:
            b_node, c_nodes = get_break_continue_node(child)
            break_nodes.extend(b_node)
            continue_nodes.extend(c_nodes)
    return break_nodes, continue_nodes


def get_edge(in_nodes: Nodes) -> Edges:
    """输入入节点，返回入边的列表，边为 (parent_id, label)"""
    edge = []
    for in_node in in_nodes:
        parent, label = in_node
        parent_id = parent["id"]
        edge.append((parent_id, label))
    return edge


class PHP_AST:
    """PHP 抽象语法树类"""

    functions: dict[str, Node] = {}
    code: str
    language: Literal["php"]
    parser: Parser
    root_node: Node
    func_num: int

    def __init__(self, language: str, code: str) -> None:
        """初始化 PHP AST"""
        parser = get_parser(language)
        self.parser = parser
        self.code = code
        self.root_node = self.parser.parse(bytes(code, "utf8")).root_node
        # 查找所有函数定义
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
        """获取节点的属性"""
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
        else:
            node_prop["text"] = text(node)

        return node_prop

    def query(
        self,
        root_node: Node,
        types: Literal["all"] | list[str] = "all",
        nest: bool = True,
    ) -> list[Node]:
        """查询特定类型的节点"""
        result = []

        def help(node):
            if types == "all" or node.type in types:
                result.append(node)
            if nest:
                for child in node.children:
                    help(child)

        help(root_node)
        return result


class PHP_CFG(PHP_AST):
    """PHP 控制流图类"""

    cfgs: dict[str, Graph] = {}  # 存放每一个函数的 CFG 图

    def __init__(self, language: str, code: str):
        super().__init__(language, code)
        self.labeled_nodes = self.get_labeled_nodes(self.root_node)

    # def get_labeled_nodes(self, node: Node) -> Dict[str, NodeInfo]:
    #     """获取所有标签节点"""
    #     labeled_nodes = {}
    #     goto_nodes = self.query(node, types=["goto_statement"], nest=True)
    #     print(f"goto_nodes: {goto_nodes}")
    #     if goto_nodes:
    #         for node in goto_nodes:
    #             print(f"node text: {text(node)}")
    #             labeled_nodes[text(node.child(1))] = self.properties(node)

    #     return labeled_nodes
    def get_labeled_nodes(self, node: Node) -> dict[str, NodeInfo]:
        """获取所有标签节点 (named_label_statement)"""
        labeled_nodes = {}
        named_label_statement_nodes = self.query(
            node, types=["named_label_statement"], nest=True
        )
        if named_label_statement_nodes:
            for label_node in named_label_statement_nodes:
                label_name_node = label_node.child(
                    0
                )  # Get the 'name' child, which is the label name
                if label_name_node:
                    label_name = text(label_name_node)
                    labeled_nodes[label_name] = self.properties(label_node)
                else:
                    print(
                        f"  Warning: No label name node found for named_label_statement: {self.text(label_node)}"
                    )  # Handle cases where child(0) might be null

        return labeled_nodes

    def create_cfg(
        self, node: Node, in_nodes: Nodes = [()]
    ) -> tuple[CFG_GRAPH, Nodes]:
        # 处理非 statement 语句
        if node.child_count == 0:
            return [], in_nodes

        # function_definition - 函数定义 (CFG 通常会为每个函数构建单独的图)
        if node.type == "function_definition":
            CFG = []
            func_node_info = self.properties(node)
            CFG.append((func_node_info, []))

            # 处理函数参数（可有可无）
            # param_nodes = self.query(
            #     node, types=["parameter_declaration", "simple_parameter"], nest=True
            # )
            # for param_node in param_nodes:
            #     param_node_info = self.properties(param_node)
            #     CFG.append((param_node_info, [(func_node_info["id"], "")]))

            # 递归处理函数体
            body = node.child_by_field_name("body")
            body_CFG, _ = self.create_cfg(body, [(func_node_info, "")])
            CFG.extend(body_CFG)

            return CFG, []

        # compound_statement - 包含多条语句的代码块，会影响控制流的嵌套结构
        elif node.type == "compound_statement":
            CFG = []
            for child in node.children:
                # 跳过 compound_statement 中的花括号（可有可无，因为最开始已经处理过 node.child_count == 0）
                if child.type == "{" or child.type == "}":
                    continue
                cfg, out_nodes = self.create_cfg(child, in_nodes)
                CFG.extend(cfg)
                in_nodes = out_nodes
            return CFG, in_nodes

        # if_statement - 条件分支
        elif node.type == "if_statement":
            """
            Standard block-based if: if (condition) statement [else if (condition) statement]* [else statement]?

            Colon-block if: if (condition) colon_block [else if (condition) colon_block]* [else colon_block]? endif;
            """
            CFG = []
            # 添加 if condition 部分的 CFG
            edge = get_edge(in_nodes)
            node_info = self.properties(node)
            CFG.append((node_info, edge))

            # 递归处理 if 的主体部分
            body = node.child_by_field_name("body")
            cfg, out_nodes = self.create_cfg(body, [(node_info, "True")])
            CFG.extend(cfg)

            # 处理 else 或者 else if 部分
            alternative = node.child_by_field_name("alternative")
            if alternative:
                cfg, al_out_nodes = self.create_cfg(
                    alternative, [(node_info, "False")]
                )
                CFG.extend(cfg)
                return CFG, out_nodes + al_out_nodes
            else:  # 只有 if
                return CFG, out_nodes + [(node_info, "False")]

        # else_clause - 处理 else 语句，也就是 alternative 部分，alternative.type == "else_clause"
        elif node.type == "else_if_clause" or node.type == "else_clause":
            body = node.child_by_field_name(
                "body"
            )  # alternative 的 body 的 type 是 if_statement
            return self.create_cfg(body, in_nodes)

        # for_statement - 处理 for 循环
        # ?: endfor 和 endforeach 的语法
        elif node.type in [
            "while_statement",
            "for_statement",
            "foreach_statement",
        ]:
            CFG = []
            # 添加 for() || foreach() || while() 部分的 CFG
            edge = get_edge(in_nodes)
            node_info = self.properties(node)
            CFG.append((node_info, edge))

            # 处理 body 部分的 CFG
            body = node.child_by_field_name("body")
            cfg, out_nodes = self.create_cfg(body, [(node_info, "True")])
            CFG.extend(cfg)

            # 将循环主体的出节点与循环的开始节点相连（循环条件为 True）
            for out_node in out_nodes:
                out_node_info, label = out_node
                out_node_id = out_node_info["id"]
                CFG.append((node_info, [(out_node_id, label)]))

            # 获取循环内的 break 和 continue 节点
            break_nodes, continue_nodes = get_break_continue_node(node)

            """
            整个循环体（不是循环主体）的出节点：
                - 有个很直观的一条边，也就是 for 循环本身的 False 条件；
                - 另一种情况就是所有的 break 节点
            """
            out_nodes = [(node_info, "False")]
            # 将 break 节点添加到 out_nodes 中
            for break_node in break_nodes:
                out_nodes.append((self.properties(break_node), ""))

            # 将 continue 节点连接到循环的开始节点
            for continue_node in continue_nodes:
                CFG.append((node_info, [(str(continue_node.id), "")]))

            return CFG, out_nodes

        # do_statement - 处理 do-while 循环
        elif node.type == "do_statement":
            CFG = []
            edge = get_edge(in_nodes)
            node_info = self.properties(node)

            # 获取循环主体
            body = node.child_by_field_name("body")

            """
            获取 do while 整体的所有入边（实际的入边指向的是 do while 的第一条语句）：
                - 上一个 statement 的 out node，也就是传入的 in_nodes
                - while statement
            """
            first_node = (
                self.properties(body.children[1])
                if body.child_count > 2
                else node_info
            )
            CFG.append((first_node, edge))
            # 将条件节点连接到循环主体的开始节点
            CFG.append((first_node, [(node_info["id"], "True")]))

            # 递归获取循环主体的 CFG。注意到这里特意设置 in_nodes 为空，因为前面已经处理了 do while 的入边
            cfg, out_nodes = self.create_cfg(body, [])
            CFG.extend(cfg)

            #  将循环主体的出节点与 do while 的条件节点相连
            edge = get_edge(out_nodes)
            CFG.append((node_info, edge))

            """
            整个循环体（不是循环主体）的出节点：
                - do while 本身的 False 条件
                - 另一种情况就是所有的 break 节点
            """
            out_nodes = [(node_info, "False")]
            # 求得循环内的 break 和 continue 节点
            break_nodes, continue_nodes = get_break_continue_node(node)

            for break_node in break_nodes:
                out_nodes.append((self.properties(break_node), ""))

            # continue 节点执行之后，跳转到的是 do while 的条件节点
            for continue_node in continue_nodes:
                CFG.append((node_info, [(str(continue_node.id), "")]))

            return CFG, out_nodes

        # switch_statement - 处理 switch 语句
        elif node.type == "switch_statement":
            CFG = []
            all_out_nodes = []

            # 添加 switch 语句的 CFG
            edge = get_edge(in_nodes)
            switch_node_info = self.properties(node)
            CFG.append((switch_node_info, edge))

            # 获取 switch 的主体部分
            body = node.child_by_field_name("body")
            # 第一个 case 的入节点
            in_nodes = [(switch_node_info, "")]
            # 循环遍历 body 中的 case 语句
            for case_node in body.children[1:-1]:
                if case_node.type == "comment":
                    continue  # case_node 是 comment 导致数组下标越界
                if case_node.children[0].type == "case":  # 如果为 case
                    index = 3
                    case_name = text(case_node.child_by_field_name("value"))
                else:
                    index = 2
                    case_name = "default"

                case_node_info = self.properties(case_node)

                """
                case 的入边有两种情况：
                    - switch 语句
                    - 上一条语句的 out_nodes
                """
                for i in range(len(in_nodes)):
                    if in_nodes[i][0] == switch_node_info:
                        # 如果 in_node 为 switch 到 case 的边，则把 edge 上的标签改为 case_name
                        in_nodes[i] = (
                            switch_node_info,
                            case_name,
                        )
                # 添加 case statement 的 CFG
                edge = get_edge(in_nodes)
                CFG.append((case_node_info, edge))

                # 循环处理 case 语句中的语句，case 里面第一条语句的入节点为 case 节点
                in_nodes = [(case_node_info, "")]
                out_nodes = []
                for child in case_node.children[index:]:
                    cfg, out_nodes = self.create_cfg(child, in_nodes)
                    CFG.extend(cfg)
                    in_nodes = out_nodes

                # 获取所有的 break 节点
                break_nodes, _ = get_break_continue_node(case_node)
                if break_nodes:
                    for break_node in break_nodes:
                        all_out_nodes.append((self.properties(break_node), ""))

                # 下一条 case 语句的入节点为当前 case 最后一条语句的 out_nodes 加上 switch 到 case 的边
                in_nodes = [(switch_node_info, "")] + out_nodes

            # 最终返回 switch 语句所有的 break 节点和最后一条 case 的 out_nodes
            return (
                CFG,
                all_out_nodes + out_nodes,
            )

        # goto_statement - 处理 goto 语句
        elif node.type == "goto_statement":
            CFG = []
            edge = get_edge(in_nodes)
            node_info = self.properties(node)
            CFG.append((node_info, edge))

            # 处理 goto 语句的 label 节点
            label_node = node.child(1)
            label_name = text(label_node)
            if label_name in self.labeled_nodes:
                label_node_info = self.labeled_nodes[label_name]
                CFG.append((label_node_info, [(node_info["id"], "")]))

            return CFG, []

        # 处理 return, break, continue 语句
        elif node.type in [
            "return_statement",
            "break_statement",
            "continue_statement",
            "exit_statement",
        ]:
            CFG = []
            edge = get_edge(in_nodes)
            node_info = self.properties(node)
            CFG.append((node_info, edge))

            return CFG, []

        # try_statement - 处理 try/catch/finally 语句
        # TODO: 无法处理 throw 语句，因为 try 块中抛出异常后的代码不会被执行，控制流直接跳转到匹配的 catch 块
        elif node.type == "try_statement":
            CFG = []

            # 添加 try 节点
            edge = get_edge(in_nodes)
            try_node_info = self.properties(node)
            CFG.append((try_node_info, edge))

            # 处理 try 块
            try_body = node.child_by_field_name("body")
            try_cfg, try_out_nodes = self.create_cfg(
                try_body, [(try_node_info, "")]
            )
            CFG.extend(try_cfg)

            # 查找 try 块中的 return 语句
            try_return_nodes = []
            for cfg_node, _ in try_cfg:
                if cfg_node["type"] == "return_statement":
                    try_return_nodes.append((cfg_node, ""))

            # 即使 try_out_nodes 为空（因为有 return），我们仍然需要将 return 节点添加为出节点
            if not try_out_nodes and try_return_nodes:
                try_out_nodes = try_return_nodes

            # 找出所有 catch 块和 finally 块
            catch_nodes = []
            finally_node = None

            for child in node.children:
                if child.type == "catch_clause":
                    catch_nodes.append(child)
                elif child.type == "finally_clause":
                    finally_node = child

            # 用于存储所有需要连接到 finally 的节点
            nodes_to_finally = []
            # 如果 try 块有出节点，添加到连接 finally 的列表
            if try_out_nodes:
                nodes_to_finally.extend(try_out_nodes)

            # 处理每个 catch 块
            for catch_node in catch_nodes:
                catch_node_info = self.properties(catch_node)

                # catch 块的入边来自 try 节点 (通过异常)
                CFG.append(
                    (catch_node_info, [(try_node_info["id"], "Exception")])
                )

                # 获取 catch 块的主体
                catch_body = catch_node.child_by_field_name("body")
                catch_cfg, catch_body_out = self.create_cfg(
                    catch_body, [(catch_node_info, "")]
                )
                CFG.extend(catch_cfg)

                # 查找 catch 块中的 return 语句
                catch_return_nodes = []
                for cfg_node, _ in catch_cfg:
                    if cfg_node["type"] == "return_statement":
                        catch_return_nodes.append((cfg_node, ""))

                # 即使 catch_body_out 为空（因为有 return），我们仍然需要将 return 节点添加为出节点
                if not catch_body_out and catch_return_nodes:
                    catch_body_out = catch_return_nodes

                # 将此 catch 块的出节点添加到需要连接 finally 的节点列表
                if catch_body_out:
                    nodes_to_finally.extend(catch_body_out)

            # 所有可能的出节点
            all_out_nodes = []

            # 处理 finally 块
            if finally_node:
                finally_node_info = self.properties(finally_node)

                # finally 的入边来自收集的所有需要连接到 finally 的节点
                finally_in_edges = []

                # 为每个需要连接到 finally 的节点创建一条边
                for out_node in nodes_to_finally:
                    finally_in_edges.append((out_node[0]["id"], ""))

                CFG.append((finally_node_info, finally_in_edges))

                # 处理 finally 块的主体
                finally_body = finally_node.child_by_field_name("body")
                finally_cfg, finally_out = self.create_cfg(
                    finally_body, [(finally_node_info, "")]
                )
                CFG.extend(finally_cfg)

                # 如果有 return 语句，最终的出节点应该是空的
                # 在转换为图时，我们会处理没有出节点的节点
                if any(
                    node[0]["type"] == "return_statement"
                    for node in nodes_to_finally
                ):
                    all_out_nodes = []
                else:
                    # 如果没有 return 节点，finally 块的出节点就是整个 try 语句的出节点
                    all_out_nodes = finally_out
            else:
                # 如果没有 finally 块，try 块和所有 catch 块的出节点都是 try 语句的出节点
                all_out_nodes = nodes_to_finally

            return CFG, all_out_nodes

        # throw 语句
        elif (
            "throw" in node.text.decode("utf-8")
            and node.type == "expression_statement"
        ):
            CFG = []
            edge = get_edge(in_nodes)
            node_info = self.properties(node)
            CFG.append((node_info, edge))

            return CFG, []

        # 处理普通语句
        elif node.type not in [
            "case_statement",
        ]:
            CFG = []
            edge = get_edge(in_nodes)
            node_info = self.properties(node)
            CFG.append((node_info, edge))

            out_nodes = [(node_info, "")]

            return CFG, out_nodes

    def convert_cfg_to_graph(self, cfg: CFG_GRAPH) -> Graph:
        """将 CFG 转换为 iGraph 图结构"""
        g = ig.Graph(directed=True)

        # 添加所有节点
        node_ids = set()
        for node_info, _ in cfg:
            node_id = node_info["id"]
            if node_id not in node_ids:
                node_ids.add(node_id)
                g.add_vertex(
                    name=node_id,
                    label=node_info["text"],
                    type=node_info["type"],
                    is_branch=node_info["is_branch"],
                )

        # 添加 exit 节点
        g.add_vertex(name="exit", label="exit", type="exit", is_branch=False)

        # 添加所有边
        for node_info, edges in cfg:
            node_id = node_info["id"]
            for parent_id, label in edges:
                if parent_id and parent_id in node_ids:
                    g.add_edge(parent_id, node_id, label=label)

        # 连接所有没有出边的节点到 exit
        for v in g.vs:
            if v["name"] != "exit" and g.outdegree(v) == 0:
                g.add_edge(v["name"], "exit", label="")

        return g

    def construct_cfg(self) -> None:
        """构造所有函数的 CFG"""
        for func_name, func_node in self.functions.items():
            cfg, _ = self.create_cfg(func_node)
            graph = self.convert_cfg_to_graph(cfg)
            self.cfgs[func_name] = graph

            # break

    def draw_graph(self, graph: Graph) -> Digraph:
        """绘制 CFG 图"""
        dot = Digraph(comment="CFG")

        # 设置节点样式
        for v in graph.vs:
            node_id = v["name"]
            label = v["label"]
            node_type = v["type"]

            # 根据节点类型设置不同的样式
            if node_type == "exit":
                dot.node(
                    node_id,
                    label,
                    shape="doublecircle",
                    style="filled",
                    fillcolor="lightblue",
                )
            elif node_type in ["function_definition", "method_declaration"]:
                dot.node(
                    node_id,
                    label,
                    shape="box",
                    style="filled",
                    fillcolor="lightgreen",
                )
            elif node_type in ["if_statement", "elseif_clause"]:
                dot.node(
                    node_id,
                    label,
                    shape="diamond",
                    style="filled",
                    fillcolor="lightyellow",
                )
            elif node_type in [
                "while_statement",
                "for_statement",
                "foreach_statement",
                "do_statement",
            ]:
                dot.node(
                    node_id,
                    label,
                    shape="box",
                    style="filled",
                    fillcolor="lightpink",
                )
            elif node_type == "return_statement":
                dot.node(
                    node_id,
                    label,
                    shape="box",
                    style="filled",
                    fillcolor="lightcoral",
                )
            elif node_type in ["break_statement", "continue_statement"]:
                dot.node(
                    node_id,
                    label,
                    shape="box",
                    style="filled",
                    fillcolor="orange",
                )
            elif node_type == "try_statement":
                dot.node(
                    node_id,
                    label,
                    shape="box",
                    style="filled",
                    fillcolor="lightcyan",
                )
            else:
                dot.node(node_id, label, shape="box")

        # 添加边
        for e in graph.es:
            source = graph.vs[e.source]["name"]
            target = graph.vs[e.target]["name"]
            label = e["label"] if "label" in e.attributes() else ""

            # 根据边的标签设置不同的样式
            if label == "True":
                dot.edge(source, target, label=label, color="green")
            elif label == "False":
                dot.edge(source, target, label=label, color="red")
            elif label == "Exception":
                dot.edge(
                    source, target, label=label, color="orange", style="dashed"
                )
            else:
                dot.edge(source, target, label=label)

        return dot

    def see_graph(
        self, pdf: bool = False, view: bool = False
    ) -> dict[str, Graph]:
        """查看所有函数的 CFG"""

        # Create output directories if they don't exist
        base_output_path = "output"
        if pdf:
            output_path = f"{base_output_path}/pdf"
        else:
            output_path = f"{base_output_path}/png"
        os.makedirs(output_path, exist_ok=True)

        for func_name, graph in self.cfgs.items():
            dot = self.draw_graph(graph)

            # 保存为 PDF 或 PNG
            try:
                if pdf:
                    dot.format = "pdf"
                    dot.render(f"{output_path}/{func_name}_cfg", view=view)
                else:
                    dot.format = "png"
                    dot.render(f"{output_path}/{func_name}_cfg", view=view)
                print(
                    f"Generated graph for {func_name} saved to {output_path}/{func_name}_cfg.{'pdf' if pdf else 'png'}"
                )
            except FileNotFoundError as e:
                if "xdg-open" in str(e):
                    # The file was saved but couldn't be opened automatically
                    print(
                        f"Generated graph for {func_name} saved to {output_path}/{func_name}_cfg.{'pdf' if pdf else 'png'}"
                    )
                    print(
                        "Note: Could not open the file automatically. The 'xdg-open' command is not available."
                    )
                else:
                    # Some other file-related error occurred
                    raise e

        return self.cfgs

    # 辅助方法：获取节点的所有出边目标
    def get_outgoing_edges(
        self, node_id: str, cfg: CFG_GRAPH
    ) -> list[tuple[str, str]]:
        """获取节点的所有出边目标及标签"""
        targets = []
        for target_info, edges in cfg:
            for src_id, label in edges:
                if src_id == node_id:
                    targets.append((target_info["id"], label))
        return targets

    # 辅助方法：获取指向特定节点的所有入边
    def get_incoming_edges(
        self, target_id: str, cfg: CFG_GRAPH
    ) -> list[tuple[str, str]]:
        """获取指向特定节点的所有入边及其标签"""
        sources = []
        for node_info, edges in cfg:
            if node_info["id"] == target_id:
                for src_id, label in edges:
                    sources.append((src_id, label))
        return sources


# 示例用法
if __name__ == "__main__":
    # 示例 PHP 代码
    php_code = """
    <?php
    function fibonacci($n) {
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
            }
            else if ($temp > 100) {
                break;
            }
            else {
                $temp = $temp * 3;
            }
            $a = $b;
            $b = $temp;
        }
        
        return $b;
    }

    function testSwitch($day) {
        switch ($day) {
            case 1:
                echo "Monday";
                break;
            case 2:
                echo "Tuesday";
                break;
            case 3:
                echo "Wednesday";
                break;
            default:
                echo "Other day";
        }
    }

    function processFile($filePath, $newContent) {
        $fileHandle = null;
        
        try {
            if (!file_exists($filePath)) {
                throw new InvalidArgumentException("File does not exist: $filePath");
            }
            
            $fileHandle = fopen($filePath, 'r+');
            if (!$fileHandle) {
                throw new RuntimeException("Unable to open file: $filePath");
            }
            
            if (fwrite($fileHandle, $newContent) === false) {
                throw new Exception("Failed to write to file");
            }
            
            echo "File processed successfully!\n";
            return true;
            
        } catch (InvalidArgumentException $e) {
            echo "Parameter error: " . $e->getMessage() . "\n";
            return false;
            
        } catch (RuntimeException $e) {
            echo "Runtime error: " . $e->getMessage() . "\n";
            
        } catch (Exception $e) {
            echo "An error occurred: " . $e->getMessage() . "\n";
            return false;
            
        } finally {
            if ($fileHandle !== null) {
                echo "Closing file handle\n";
                fclose($fileHandle);
            }
            echo "Function execution completed\n";
        }
    }

    function calculateSum($limit) {
        $sum = 0;
        $i = 1;
        
        goto startLoop;
        
        endLoop:
        return $sum;
        
        startLoop:
        do {
            $sum += $i;
            $i++;
            
            if ($i == floor($limit / 2) + 1) {
                goto halfwayMessage;
            }
            
            continueLoop:
        } while ($i <= $limit);
        
        goto endLoop;
        
        halfwayMessage:

        if ($sum > 100) {
            echo "Total sum exceeds 100, terminating script. Current sum: " . $sum . PHP_EOL;
            exit; // 终止脚本执行
        }

        goto continueLoop;
    }
    
    ?>
    """

    # 构造 CFG
    php_cfg = PHP_CFG("php", php_code)

    php_cfg.construct_cfg()

    # 查看 CFG
    php_cfg.see_graph(pdf=False, view=False)
