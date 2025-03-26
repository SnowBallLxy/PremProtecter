import json
from pathlib import Path

from CFG.cfg_builder import PHP_CFG
from CG import CallGraphBuilder
from parse.find_path_conditions import find_path_conditions


def update_called_funtions_conditions(file_path):
    with open(file_path) as f:
        call_graph = json.load(f)

    for function_name, function_info in call_graph["functions"].items():
        # skip global function
        if function_info["name"] == "global":
            continue

        print(f"\n\nProcessing caller: {function_name}")
        code = "<?php\n" + function_info["function_text"] + "\n?>"
        php_cfg = PHP_CFG("php", code)
        cfgs = php_cfg.construct_cfg()

        if "::" in function_name:
            function_name = function_name.split("::")[1]
        else:
            function_name = function_name.split(":")[1]
        cfg = cfgs[function_name]

        for called_name, called_info_list in function_info["calls"].items():
            print(f"Processing called: {called_name}")
            for called_info in called_info_list:
                print(
                    f"Processing called function: {called_info['called_name']} at line: {called_info['line']}"
                )

                row = called_info["line"] - function_info["line_start"]
                statement, all_path_conditions = find_path_conditions(cfg, row)

                print(f"statement: {statement}")
                print(f"all_path_conditions: {all_path_conditions}")

                called_info["conditions"] = all_path_conditions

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
                                print(
                                    "  (No branch conditions - direct execution)"
                                )
                            else:
                                for branch_text, condition in path:
                                    print(f"  - {branch_text} : {condition}")
                else:
                    print(f"No statement found at row {row}")

        # update call_graph
        with open(file_path, "w") as f:
            json.dump(call_graph, f, indent=4, ensure_ascii=False)


if __name__ == "__main__":
    project_dir = Path(
        "/home/huhu/work/PremProtecter/samples/download-plugin_3159759"
    )
    output_file = Path(f"./output/{project_dir.name}_call_graph.json")
    builder = CallGraphBuilder(lang="php")

    call_graph = builder.analyze_project(project_dir)

    builder.save_to_file(output_file)

    # print(call_graph)

    update_called_funtions_conditions(output_file)

    # for function_name, function_info in call_graph["functions"].items():
    #     if function_name == "sample/sample.php:fibonacci":
    #         # print(function_info["function_text"])
    #         code = "<?php\n" + function_info["function_text"] + "\n?>"
    #         php_cfg = PHP_CFG("php", code)
    #         cfgs = php_cfg.construct_cfg()

    #         cfg = cfgs[function_name.split(":")[1]]

    #         print(f"cfg: {cfg}")

    #         # 函数调用的 row = called row - function_info["line_start"]
    #         row = 16

    #         statement, all_path_conditions = find_path_conditions(cfg, row)

    #         print(f"statement: {statement}")
    #         print(f"all_path_conditions: {all_path_conditions}")

    #         if statement:
    #             print(f"Statement at row {row}: {statement['text']}")
    #             print(f"Node type: {statement['type']}")
    #             print(
    #                 f"Node range: {statement['start'].row}:{statement['start'].column} - {statement['end'].row}:{statement['end'].column}"
    #             )

    #             if not all_path_conditions:
    #                 print(
    #                     "\nNo specific path conditions found (statement is always executed or not reachable)"
    #                 )
    #             else:
    #                 print(
    #                     f"\nFound {len(all_path_conditions)} possible execution paths:"
    #                 )

    #                 for i, path in enumerate(all_path_conditions, 1):
    #                     print(f"\nPath {i}:")
    #                     if not path:
    #                         print("  (No branch conditions - direct execution)")
    #                     else:
    #                         for branch_text, condition in path:
    #                             print(f"  - {branch_text} : {condition}")
    #         else:
    #             print(f"No statement found at row {row}")
