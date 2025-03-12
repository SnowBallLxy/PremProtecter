"""
CallChain package for PHP code analysis.

This package provides tools for analyzing PHP code, including:
- Abstract Syntax Tree (AST) parsing
- Control Flow Graph (CFG) generation
- Graph visualization

Main classes:
- PHP_AST: PHP Abstract Syntax Tree parser
- PHP_CFG: PHP Control Flow Graph generator
"""

# Export the main classes
from .ast_parser import PHP_AST
from .cfg_builder import PHP_CFG
from .graph_visualizer import draw_graph, save_graph

__all__ = ["PHP_AST", "PHP_CFG", "draw_graph", "save_graph"]
