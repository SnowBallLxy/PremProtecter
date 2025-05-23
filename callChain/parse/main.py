"""
Test script for the refactored modules.
"""

from CFG.cfg_builder import PHP_CFG

from .parse import find_path_conditions_with_variables


def main():
    """
    Test the refactored modules with a simple PHP function.
    """
    PHP_CODE = """
    <?php
        function test($n) {
            if ($n < 0) {
                $n = 0;
            }
            if ($n <= 1) {
                if ($n == 0) {
                    return $n;
                }
            }

            $a = 0;
            $b = 1;

            for ($i = 2; $i <= $n; $i++) {
                $temp = $a + $b;
                if ($temp % 5 == 0) {
                    continue;
                }
                else if ($temp % 3 == 0) {
                    break;
                }
                if ($temp %2 == 0) {
                    $temp = $temp * 2;
                    if ($temp > 100) {
                        $temp = $temp * 3;
                    }
                    testSwitch($temp);
                }
                else if ($temp > 100) {
                    break;
                }
                else {
                    $temp = $temp * 3;
                    die("die");
                }
                $a = $b;
                $b = $temp;
                testSwitch($temp);
            }

            return $b;
        }
    ?>
    """

    code_cfg = PHP_CFG("php", PHP_CODE)
    code_root_node = code_cfg.root_node
    cfgs = code_cfg.construct_cfg()

    # Get the CFG for the function
    cfg = cfgs["test"]
    print("CFG constructed successfully")
    print(f"cfg: {cfg}")

    # Test with row 23 (the second testSwitch call)
    row = 28

    statement, paths_with_variables = find_path_conditions_with_variables(
        cfg, row, code_root_node, "testSwitch"
    )

    print(f"\nStatement: {statement['text'] if statement else None}\n")
    print(
        f"Found {len(paths_with_variables) if paths_with_variables else 0} possible execution paths\n"
    )

    if statement:
        print(f"Found function call: {statement['text']}")
        print(f"Node type: {statement['type']}")
        print(
            f"Node range: {statement['start'].row}:{statement['start'].column} - {statement['end'].row}:{statement['end'].column}"
        )

        if not paths_with_variables:
            print("\nNo execution paths found")
        else:
            print(
                f"\nFound {len(paths_with_variables)} possible execution paths:"
            )

            for i, path in enumerate(paths_with_variables, 1):
                print(f"\nPath {i}:")

                # Print conditions for this path
                if not path["conditions"]:
                    print("  (No branch conditions - direct execution)")
                else:
                    print("  Conditions:")
                    for branch_info in path["conditions"]:
                        branch_text = branch_info["condition"]
                        condition = branch_info["value"]
                        print(f"    - {branch_text} : {condition}")

                # Print variable assignments for this path
                print("  Assign Statements:")
                for var_name, assignments in path["assign_stmts"].items():
                    print(f"    {var_name}:")
                    if not assignments:
                        print("      (No assignments found)")
                    else:
                        for assignment in assignments:
                            # Display only the text of the assignment without repeating the value
                            print(
                                f"      Line {assignment['line']}: {assignment['text']}"
                            )


if __name__ == "__main__":
    main()
