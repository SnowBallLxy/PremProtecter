# CFG Path Condition Finder

This tool analyzes a Control Flow Graph (CFG) to find all possible execution paths that lead to a specific statement at a given line number.

## Overview

Given a CFG representation of a function and a specific line number, this tool:

1. Identifies the statement at the specified line
2. Traces all possible execution paths that lead to that statement
3. Extracts the branch conditions along each path

## How It Works

The solution uses a depth-first search (DFS) algorithm to traverse the CFG backward from the target statement to find all possible execution paths. 

### Key Components

- `find_statement_at_row`: Finds the most specific statement at the given row
- `find_all_paths`: Discovers all possible execution paths from the function entry to the target statement
- `extract_branch_conditions`: Extracts only the branch conditions from the paths
- `find_path_conditions`: The main function that combines all the above

### CFG Structure

The CFG is expected to be a list of tuples, where each tuple contains:
1. A node information dictionary with fields:
   - `id`: Unique identifier for the node
   - `type`: The statement type (e.g., "if_statement", "expression_statement")
   - `start` and `end`: Position of the statement in source code
   - `is_branch`: Whether the node represents a branching condition
   - `text`: The statement text
2. A list of parent nodes, where each parent is represented as a tuple:
   - `parent_id`: The ID of the parent node
   - `branch_condition`: The branch condition from the parent (e.g., "True", "False")

## Usage

```python
from test import CFG  # Your CFG data
from find_path_conditions import find_path_conditions

# Find path conditions for statement at row 22
row = 22
statement, all_path_conditions = find_path_conditions(CFG, row)

# Display results
if statement:
    print(f"Statement at row {row}: {statement['text']}")
    
    for i, path in enumerate(all_path_conditions, 1):
        print(f"Path {i}:")
        for branch_text, condition in path:
            print(f"  - {branch_text} : {condition}")
```

## Example

For a statement like `$temp = $temp * 3;` at row 22, the tool might find paths like:

Path 1:
- `if (($n <= 1))` : False
- `for (for($i = 2;$i <= $n;$i++)` : True
- `if (($temp % 5 == 0))` : False
- `if (($temp %2 == 0))` : False
- `if (($temp > 100))` : False

Path 2:
- (Another possible path)

## Files

- `find_path_conditions.py`: The main implementation
- `example_usage.py`: Example script demonstrating how to use the tool
- `test.py`: Contains the sample CFG data 