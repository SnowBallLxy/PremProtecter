import concurrent.futures
import json
import signal
from copy import deepcopy
from pathlib import Path

from CFG.cfg_builder import PHP_CFG
from CG import CallGraphBuilder
from parse.parse import find_path_conditions_with_variables
from tqdm import tqdm


def timeout_handler(signum, frame):
    raise TimeoutError("Function processing timed out")


def update_called_functions_conditions_and_arguments(file_path):
    with open(file_path) as f:
        call_graph = json.load(f)

    total_functions = sum(
        1
        for func_info in call_graph["functions"].values()
        if func_info["name"] != "global"
    )

    # 使用 ProcessPoolExecutor 处理函数
    with concurrent.futures.ProcessPoolExecutor(max_workers=10) as executor:
        # 提交所有任务
        future_to_func = {
            executor.submit(
                process_single_function, function_name, function_info
            ): function_name
            for function_name, function_info in call_graph["functions"].items()
        }

        # 收集结果
        for future in tqdm(
            concurrent.futures.as_completed(future_to_func),
            total=total_functions,
            desc="Processing functions",
        ):
            try:
                function_name, updated_info = future.result()
                call_graph["functions"][function_name] = updated_info
            except Exception as e:
                print(
                    f"Error processing function {future_to_func[future]}: {e}"
                )

    with open(file_path, "w") as f:
        json.dump(call_graph, f, indent=4, ensure_ascii=False)


def process_single_function(function_name, function_info):
    """Process a single function and return its updated calls information"""
    function_info = deepcopy(function_info)
    if function_info["name"] == "global":
        return function_name, function_info

    print(f"\n\nProcessing caller: {function_name}")
    code = "<?php\n" + function_info["function_text"] + "\n?>"
    code_cfg = PHP_CFG("php", code)
    code_root_node = code_cfg.root_node
    cfgs = code_cfg.construct_cfg()

    normalized_name = (
        function_name.split("::")[1]
        if "::" in function_name
        else function_name.split(":")[1]
    )
    cfg = cfgs[normalized_name]

    for callee_name, callee_info_list in function_info["calls"].items():
        for callee_info in callee_info_list:
            # Set timeout signal
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(5)  # Set 5 seconds timeout

            try:
                process_called_function(
                    callee_info, function_info, cfg, code_root_node
                )
            except TimeoutError:
                print(
                    f"Function {callee_info['called_name']} processing timed out, skipping..."
                )
            finally:
                signal.alarm(0)  # Disable the alarm

    return function_name, function_info


def process_called_function(callee_info, function_info, cfg, code_root_node):
    print(
        f"Processing called function: {callee_info['called_name']} at line: {callee_info['line']}"
    )

    row = callee_info["line"] - function_info["line_start"]
    statement, paths_with_variables = find_path_conditions_with_variables(
        cfg, row, code_root_node, callee_info["called_name"]
    )

    # Update the callee_info with paths
    callee_info["paths"] = paths_with_variables
    if "conditions" in callee_info:
        del callee_info["conditions"]

    # print_debug_info(statement, paths_with_variables, row)


def print_debug_info(statement, paths_with_variables, row):
    print(f"statement: {statement}")
    print(f"paths_with_variables: {paths_with_variables}")

    if not statement:
        print(f"No statement found at row {row}")
        return

    print(f"Statement at row {row}: {statement['text']}")
    print(f"Node type: {statement['type']}")
    print(
        f"Node range: {statement['start'].row}:{statement['start'].column} - {statement['end'].row}:{statement['end'].column}"
    )

    if not paths_with_variables:
        print(
            "\nNo specific path conditions found (statement is always executed or not reachable)"
        )
        return

    print(f"\nFound {len(paths_with_variables)} possible execution paths:")

    for i, path in enumerate(paths_with_variables, 1):
        print(f"\nPath {i}:")
        if not path["conditions"]:
            print("  (No branch conditions - direct execution)")
        else:
            for branch_text, condition in path["conditions"]:
                print(f"  - {branch_text} : {condition}")

        print("  Variables:")
        for var_name, assignments in path["assign_stmts"].items():
            print(f"    {var_name}:")
            if not assignments:
                print("      (No assignments found)")
            else:
                for assignment in assignments:
                    print(
                        f"      Line {assignment['line']}: {assignment['text']}"
                    )


if __name__ == "__main__":
    project_dir = Path(
        "/home/huhu/work/PremProtecter/callChain/sample/profilegrid-user-profiles-groups-and-communities_3266741"
    )
    output_file = Path(f"./output/{project_dir.name}_call_graph.json")

    # create Call Graph
    builder = CallGraphBuilder(lang="php")
    call_graph = builder.analyze_project(project_dir)
    builder.save_to_file(output_file)

    # update called functions with condition paths and arguments
    update_called_functions_conditions_and_arguments(output_file)
