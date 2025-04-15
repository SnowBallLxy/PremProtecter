# Refactored Path Condition and Parameter Tracking Modules

This directory contains refactored versions of the path condition finding and parameter tracking modules.

## Directory Structure

```
callChain/parse/refactored/
├── __init__.py
├── path_conditions/
│   ├── __init__.py
│   ├── node_utils.py         # Node finding and mapping utilities
│   ├── path_tracer.py        # Path tracing algorithms
│   └── condition_finder.py   # Main path condition finder
├── parameter_tracking/
│   ├── __init__.py
│   ├── variable_finder.py    # Variable extraction utilities
│   ├── node_analyzer.py      # Node analysis for variables
│   └── parameter_tracker.py  # Main parameter tracking
└── main_tracker.py           # Main entry point that combines both modules
```

## Module Descriptions

### Path Conditions

- **node_utils.py**: Contains utilities for finding and mapping nodes in the CFG
  - `find_statement_at_row`: Finds the statement at a specific row
  - `build_node_map`: Builds a map from node ID to node information
  - `build_node_children_map`: Builds a map of node ID to its children

- **path_tracer.py**: Contains the path tracing algorithm
  - `trace_path_to_statement`: Traces all possible paths to a statement

- **condition_finder.py**: Main module for finding path conditions
  - `find_path_conditions`: Finds all path conditions to a statement

### Parameter Tracking

- **variable_finder.py**: Contains utilities for finding variables
  - `find_all_variable_names`: Finds all variable names in a node
  - `extract_callee_node`: Extracts the callee node from a function call
  - `extract_callee_args_and_variables`: Extracts arguments and variables from a function call
  - `find_node_by_id`: Finds a node by its ID

- **node_analyzer.py**: Contains utilities for analyzing nodes
  - `get_nodes_before_line`: Gets all nodes before a specific line
  - `is_included_assignment_expression`: Checks if a node is an assignment expression
  - `get_nodes_in_path`: Gets all nodes in a specific path
  - `get_expression_statements_before_line`: Gets all expression statements before a line
  - `get_expression_statements_before_line_recursive`: Gets all expression statements recursively

- **parameter_tracker.py**: Main module for tracking parameters
  - `update_path_info`: Updates path information with variable assignments
  - `track_parameter_values`: Tracks parameter values for a function call
  - `delete_id_key_in_conditions`: Deletes the ID key in conditions

### Main Entry Point

- **main_tracker.py**: Combines both modules
  - `find_path_conditions_with_variables`: Finds all path conditions and tracks variables

## Usage

```python
from callChain.parse.refactored.main_tracker import find_path_conditions_with_variables

# Given a CFG, a row number, a root node, and a callee name
statement, paths_with_variables = find_path_conditions_with_variables(
    cfg, row, root_node, callee_name
)

# Process the results
if statement:
    print(f"Found function call: {statement['text']}")
    
    for path in paths_with_variables:
        # Access conditions
        conditions = path["conditions"]
        
        # Access variable assignments
        variables = path["variables"]
```
