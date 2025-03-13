"""
Control Flow Graph (CFG) builder for PHP code.
"""

import igraph as ig
from tree_sitter import Node

from .ast_parser import PHP_AST
from .cfg_node_handlers import NodeHandlers
from .graph_visualizer import save_graph
from .utils import CFG_GRAPH, NodeInfo, text


class PHP_CFG(PHP_AST):
    """PHP Control Flow Graph class."""

    cfgs: dict[str, ig.Graph] = {}  # CFG graph for each function

    def __init__(self, language: str, code: str):
        """Initialize PHP CFG."""
        super().__init__(language, code)
        self.labeled_nodes = self.get_labeled_nodes(self.root_node)
        self.node_handlers = NodeHandlers(self.properties, self.labeled_nodes)

    def get_labeled_nodes(self, node: Node) -> dict[str, NodeInfo]:
        """Get all labeled nodes (named_label_statement)."""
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
                        f"  Warning: No label name node found for named_label_statement: {text(label_node)}"
                    )

        return labeled_nodes

    def create_cfg(
        self, node: Node, in_nodes: list[tuple[NodeInfo, str]] = [()]
    ) -> tuple[CFG_GRAPH, list[tuple[NodeInfo, str]]]:
        """Create CFG for node and return it and outgoing nodes."""
        return self.node_handlers.handle_node(node, in_nodes)

    def convert_cfg_to_graph(self, cfg: CFG_GRAPH) -> ig.Graph:
        """Convert CFG to igraph Graph structure."""
        g = ig.Graph(directed=True)

        # Add all nodes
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

        # Add exit node
        g.add_vertex(name="exit", label="exit", type="exit", is_branch=False)

        # Add all edges
        for node_info, edges in cfg:
            node_id = node_info["id"]
            for parent_id, label in edges:
                if parent_id and parent_id in node_ids:
                    g.add_edge(parent_id, node_id, label=label)

        # Connect all nodes without outgoing edges to exit
        for v in g.vs:
            if v["name"] != "exit" and g.outdegree(v) == 0:
                g.add_edge(v["name"], "exit", label="")

        return g

    def construct_cfg(self) -> dict[str, ig.Graph]:
        """Construct CFG for all functions."""
        raw_cfgs = {}
        for func_name, func_node in self.functions.items():
            cfg, _ = self.create_cfg(func_node)
            raw_cfgs[func_name] = cfg

            graph = self.convert_cfg_to_graph(cfg)
            self.cfgs[func_name] = graph

            # print(f"Constructed CFG for {func_name}")
            # print(f"CFG: {cfg}")

            # break

        return raw_cfgs

    def see_graph(
        self, pdf: bool = False, view: bool = False
    ) -> dict[str, ig.Graph]:
        """View all function CFGs and save them to files."""
        for func_name, graph in self.cfgs.items():
            save_graph(graph, func_name, pdf, view)
        return self.cfgs

    # Helper method: Get all outgoing edges from a node
    def get_outgoing_edges(
        self, node_id: str, cfg: CFG_GRAPH
    ) -> list[tuple[str, str]]:
        """Get all outgoing edges from node with targets and labels."""
        targets = []
        for target_info, edges in cfg:
            for src_id, label in edges:
                if src_id == node_id:
                    targets.append((target_info["id"], label))
        return targets

    # Helper method: Get all incoming edges to a node
    def get_incoming_edges(
        self, target_id: str, cfg: CFG_GRAPH
    ) -> list[tuple[str, str]]:
        """Get all incoming edges to node with sources and labels."""
        sources = []
        for node_info, edges in cfg:
            if node_info["id"] == target_id:
                for src_id, label in edges:
                    sources.append((src_id, label))
        return sources
