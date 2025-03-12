# PHP Control Flow Graph Generator

This package provides functionality to generate Control Flow Graphs (CFGs) for PHP code. It leverages tree-sitter for parsing the PHP code into an Abstract Syntax Tree (AST) and then converts it to a CFG representation.

## Features

- Parse PHP code into an Abstract Syntax Tree (AST)
- Generate Control Flow Graphs (CFG) for all functions in the code
- Visualize CFGs using Graphviz
- Support for various PHP control structures:
  - Conditionals (if, else, elseif)
  - Loops (for, foreach, while, do-while)
  - Switch statements
  - Try-catch-finally blocks
  - Goto statements
  - Break and continue statements

## Directory Structure

```
callChain/
├── __init__.py          # Package initialization
├── ast_parser.py        # PHP AST parser
├── cfg_builder.py       # PHP CFG builder
├── cfg_node_handlers.py # Handlers for different node types
├── example.py           # Example code integrated with the package
├── graph_visualizer.py  # CFG visualization utilities
├── run_example.py       # Standalone example script
├── utils.py             # Utility functions
└── README.md            # This file
```

## Requirements

- Python 3.8+
- tree-sitter
- tree-sitter-language-pack
- igraph
- graphviz

## Usage

### Basic Example

```python
from callChain.cfg_builder import PHP_CFG

# Your PHP code
php_code = """
<?php
function example($x) {
    if ($x > 0) {
        echo "Positive";
    } else {
        echo "Non-positive";
    }
}
?>
"""

# Create CFG instance
php_cfg = PHP_CFG("php", php_code)

# Construct CFG for all functions
php_cfg.construct_cfg()

# Visualize and save CFGs
php_cfg.see_graph(pdf=False, view=False)
```

### Running the Example

You can run the included example directly:

```bash
python callChain/run_example.py
```

This will generate CFGs for all functions in the example PHP code and save them as PNG files in the `output/png` directory.

## Implementation Details

1. **PHP_AST** parses PHP code into an AST using tree-sitter
2. **PHP_CFG** extends PHP_AST to generate CFGs:
   - It creates a CFG for each function in the code
   - Handles various control structures using specialized handlers
   - Converts the CFG to an igraph Graph object for visualization
3. **NodeHandlers** contains methods to handle different statement types
4. **Graph visualization** converts the CFGs to Graphviz format for viewing

## Visualization

The CFG is visualized with different node colors and shapes based on the node type:
- Function nodes are light green boxes
- Conditional nodes are yellow diamonds
- Loop nodes are pink boxes
- Return statement nodes are light coral boxes
- Break/continue nodes are orange boxes
- Try statement nodes are light cyan boxes
- Exit node is a light blue double circle

Edges are also color-coded:
- True branches are green
- False branches are red
- Exception edges are orange dashed lines 