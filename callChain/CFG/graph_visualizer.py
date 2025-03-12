"""
Graph visualization utilities for CFG.
"""

import os

import igraph as ig
from graphviz import Digraph


def draw_graph(graph: ig.Graph) -> Digraph:
    """Draw a CFG graph using Graphviz."""
    dot = Digraph(comment="CFG")

    # Set node styles
    for v in graph.vs:
        node_id = v["name"]
        label = v["label"]
        node_type = v["type"]

        # Style nodes based on type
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

    # Add edges
    for e in graph.es:
        source = graph.vs[e.source]["name"]
        target = graph.vs[e.target]["name"]
        label = e["label"] if "label" in e.attributes() else ""

        # Style edges based on label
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


def create_output_directory(pdf: bool = False) -> str:
    """Create output directory for graph files."""
    base_output_path = "output"
    if pdf:
        output_path = f"{base_output_path}/pdf"
    else:
        output_path = f"{base_output_path}/png"
    os.makedirs(output_path, exist_ok=True)
    return output_path


def save_graph(
    graph: ig.Graph, func_name: str, pdf: bool = False, view: bool = False
) -> None:
    """Save CFG graph to file."""
    dot = draw_graph(graph)
    output_path = create_output_directory(pdf)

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
