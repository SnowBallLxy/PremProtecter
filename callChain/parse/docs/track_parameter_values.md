# Parameter Value Tracking Module

This module extends the existing path conditions functionality to track the assignment history of parameters passed to function calls.

## Purpose

The main purpose of this module is to:

1. Find all possible execution paths to a function call
2. For each path, track the conditions that must be satisfied
3. For each path, track the history of assignments to the variables used as parameters in the function call

This allows for more comprehensive analysis of code, as you can see not only under what conditions a function is called, but also what values the parameters might have along different execution paths.

## How It Works

The module combines the existing CFG (Control Flow Graph) and path condition analysis with additional tracking of variable assignments:

1. It identifies a function call at a specific line
2. It traces all possible execution paths from the function entry to that call
3. For each path, it identifies all nodes that could be executed in that path
4. It then scans those nodes for assignment operations to variables that are later used as parameters
5. For each parameter, it builds a history of assignments along each path

## Data Structure

The module outputs paths in the following format:

```json
[
  {
    "conditions": [
      ["if (condition1)", "True"],
      ["if (condition2)", "False"]
    ],
    "variables": {
      "param1": [
        {
          "line": 10,
          "text": "$param1 = 'value';"
        }
      ],
      "param2": [
        {
          "line": 12,
          "text": "$param2 = get_options();"
        }
      ]
    }
  },
  // Additional paths...
]
```

## Integration with Call Graph

In `run.py`, the existing `conditions` field in the call graph has been replaced with a `paths` field that contains both conditions and variable assignments:

```json
"unknown:add_settings_error": [
  {
    "line": 22,
    "called_name": "add_settings_error",
    "context": null,
    "paths": [
      {
        "conditions": [
          ["if (condition1)", "True"],
          ["if (condition2)", "False"]
        ],
        "variables": {
          "param1": [
            {
              "line": 10,
              "text": "$param1 = 'value';"
            }
          ],
          "param2": [
            {
              "line": 12,
              "text": "$param2 = get_options();"
            }
          ]
        }
      }
    ]
  }
]
```

## Usage

To use this module in your code:

```python
from parse.track_parameter_values import find_path_conditions_with_variables

# Given a CFG and a line number where a function is called
statement, paths = find_path_conditions_with_variables(cfg, row)

# Process the paths
for path in paths:
    # Access conditions
    conditions = path["conditions"]
    
    # Access variable assignments
    variables = path["variables"]
    for var_name, assignments in variables.items():
        for assignment in assignments:
            line = assignment["line"]
            text = assignment["text"]
```

## Example

See `example_track_parameters.py` for a complete example of how to use this module with a simple PHP function.

## Limitations

- The current implementation uses a simplified approach to determine which nodes are executed in a path
- Parameter extraction from function calls is basic and may not handle complex expressions perfectly
- Assignment detection is based on text analysis and may miss some complex patterns
- Array and object property assignments are not fully tracked (only direct variable assignments)

Future enhancements could address these limitations to provide more comprehensive tracking. 