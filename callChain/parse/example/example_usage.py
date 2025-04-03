from output_cfg_example import CFG

from ..find_path_conditions import find_path_conditions


def analyze_row(row):
    """Analyze a specific row and display the results"""
    print(f"\n{'='*50}")
    print(f"Analyzing row {row}")
    print(f"{'='*50}")

    statement, all_path_conditions = find_path_conditions(CFG, row)
    print(f"statement: {statement}")
    print(f"all_path_conditions: {all_path_conditions}")

    if statement:
        print(f"Statement at row {row}: {statement['text']}")
        print(f"Node type: {statement['type']}")
        print(
            f"Node range: {statement['start'].row}:{statement['start'].column} - {statement['end'].row}:{statement['end'].column}"
        )

        if not all_path_conditions:
            print(
                "\nNo specific path conditions found (statement is always executed or not reachable)"
            )
        else:
            print(
                f"\nFound {len(all_path_conditions)} possible execution paths:"
            )

            for i, path in enumerate(all_path_conditions, 1):
                print(f"\nPath {i}:")
                if not path:
                    print("  (No branch conditions - direct execution)")
                else:
                    for branch_text, condition in path:
                        print(f"  - {branch_text} : {condition}")
    else:
        print(f"No statement found at row {row}")


def main():
    # Test with different rows to demonstrate various cases

    # Row 4: The return statement in the first if condition
    # analyze_row(4)

    # # Row 7: The first assignment statement after the if condition
    # analyze_row(7)

    # # Row 13: The continue statement inside a nested if
    # analyze_row(13)

    # # Row 16: The temp multiplication inside one branch
    # analyze_row(16)

    # # Row 22: Another temp multiplication with multiple conditions
    # analyze_row(22)

    # Row 28: The final return statement
    analyze_row(28)


if __name__ == "__main__":
    main()
