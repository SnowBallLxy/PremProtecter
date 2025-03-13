import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from tree_sitter_language_pack import get_language, get_parser


class CallGraphBuilder:
    def __init__(self, lang="php"):
        self.lang = lang
        self.parser, self.language = self._setup_parser()
        self.call_graph = {
            "functions": {},
            "metadata": {
                "language": self.lang,
                "analyzed_time": None,
                "project_name": None,
            },
        }

    def _setup_parser(self):
        tree_sitter_parser = get_parser(self.lang)
        tree_sitter_language = get_language(self.lang)
        return tree_sitter_parser, tree_sitter_language

    def _load_query(self, query_file: str) -> str:
        """Load a query from a file"""
        with open(query_file) as f:
            return f.read()

    def _get_class_definitions(
        self, captures: dict[str, list], source_code: str
    ) -> dict[str, Any]:
        """Extract class definitions from captures"""
        class_defs = {}
        for capture_name, nodes in captures.items():
            if capture_name == "definition.class":
                for node in nodes:
                    name_node = node.child_by_field_name("name")
                    if name_node:
                        class_name = source_code[
                            name_node.start_byte : name_node.end_byte
                        ]
                        class_defs[class_name] = node
                        print(f"找到类定义: {class_name}")
        return class_defs

    def _get_function_context(
        self, node: Any, class_defs: dict[str, Any]
    ) -> str:
        """Determine the class context of a function"""
        class_context = ""
        parent = node.parent
        while parent:
            if parent in class_defs.values():
                for class_name, class_node in class_defs.items():
                    if parent == class_node:
                        class_context = class_name
                        break
                break
            parent = parent.parent
        return class_context

    def _create_function_info(
        self, node: Any, function_name: str, class_context: str, file_path: str
    ) -> tuple[str, dict[str, Any]]:
        """Create function information dictionary"""
        if class_context:
            function_id = f"{file_path}:{class_context}::{function_name}"
            display_name = f"{class_context}::{function_name}"
        else:
            function_id = f"{file_path}:{function_name}"
            display_name = function_name

        function_info = {
            "id": function_id,
            "name": display_name,
            "function_name": function_name,
            "function_text": node.text.decode("utf-8"),
            "class_name": class_context if class_context else None,
            "file_path": file_path,
            "line_start": node.start_point[0],
            "line_end": node.end_point[0],
            "called_by": {},
            "calls": {},
            "call_constraints": {},
        }
        return function_id, function_info

    def _extract_function_definitions(
        self, root_node: Any, file_path: str, source_code: str
    ):
        """提取文件中的所有函数定义"""
        query_string = self._load_query("./query/function.scm")
        query = self.language.query(query_string)
        captures = query.captures(root_node)

        class_defs = self._get_class_definitions(captures, source_code)

        for capture_name, nodes in captures.items():
            if capture_name == "definition.function":
                for node in nodes:
                    name_node = node.child_by_field_name("name")
                    if name_node:
                        function_name = name_node.text.decode("utf-8")
                        # print(f"Function Name: {function_name}")

                        class_context = self._get_function_context(
                            node, class_defs
                        )
                        function_id, function_info = self._create_function_info(
                            node, function_name, class_context, file_path
                        )
                        self.call_graph["functions"][function_id] = (
                            function_info
                        )

    def _get_call_context(self, parent_node: Any) -> str | None:
        """Extract the context of a function call"""
        if not parent_node:
            return None

        if parent_node.type == "member_call_expression":
            object_node = parent_node.child_by_field_name("object")
            return object_node.text.decode("utf-8") if object_node else None
        elif parent_node.type == "scoped_call_expression":
            scope_node = parent_node.child_by_field_name("scope")
            return scope_node.text.decode("utf-8") if scope_node else None
        return None

    def _find_caller_function(
        self, call_line: int, file_functions: dict[str, Any]
    ) -> str | None:
        """Find the function that contains the call"""
        for func_id, func_info in file_functions.items():
            if func_info["line_start"] <= call_line <= func_info["line_end"]:
                return func_id
        return None

    def _get_possible_called_ids(
        self,
        file_path: str,
        called_function_name: str,
        class_context: str | None,
        caller_class: str | None,
    ) -> list[str]:
        """Generate possible IDs for the called function"""

        possible_ids = []
        # 如果调用者是全局上下文，则从 call_graph 中获取 called_function_name 函数的 class_name
        # TODO：这相当于是从项目中全部的函数进行寻找，是不对的，应该将范围限制在：当前 file 以及 import 的文件中
        for func_id, func_info in self.call_graph["functions"].items():
            if func_info["function_name"] == called_function_name:
                possible_ids.append(func_id)

        return possible_ids
        # if caller_class == "global":
        #     for func_id, func_info in self.call_graph["functions"].items():
        #         if func_info["function_name"] == called_function_name:
        #             possible_ids.append(func_id)
        #     return possible_ids

        # if class_context:
        #     possible_ids.append(
        #         f"{file_path}:{class_context}::{called_function_name}"
        #     )
        # possible_ids.append(f"{file_path}:{called_function_name}")
        # if caller_class:
        #     possible_ids.append(
        #         f"{file_path}:{caller_class}::{called_function_name}"
        #     )
        return possible_ids

    def _record_call(
        self, caller_id: str, called_id: str, call_info: dict[str, Any]
    ):
        """Record the call relationship between functions"""
        caller = self.call_graph["functions"][caller_id]

        if called_id in self.call_graph["functions"]:
            # Record in caller's "calls"
            if called_id not in caller["calls"]:
                caller["calls"][called_id] = []
            caller["calls"][called_id].append(call_info)

            # Record in callee's "called_by"
            called = self.call_graph["functions"][called_id]
            if caller_id not in called["called_by"]:
                called["called_by"][caller_id] = []
            called["called_by"][caller_id].append(call_info)
        else:
            # Record unknown function call
            unknown_id = f"unknown:{called_id}"
            if unknown_id not in caller["calls"]:
                caller["calls"][unknown_id] = []
            caller["calls"][unknown_id].append(call_info)

    def _extract_function_calls(self, root_node: Any, file_path: str):
        """提取文件中的所有函数调用关系"""
        print(f"\nAnalyzing function calls in file: {file_path}")

        query_string = self._load_query("./query/call.scm")
        query = self.language.query(query_string)
        captures = query.captures(root_node)

        file_functions = {
            func_id: func_info
            for func_id, func_info in self.call_graph["functions"].items()
            if func_info["file_path"] == file_path
        }

        # 创建一个全局上下文的函数信息
        global_context_id = f"{file_path}:global"
        if global_context_id not in self.call_graph["functions"]:
            self.call_graph["functions"][global_context_id] = {
                "id": global_context_id,
                "name": "global",
                "function_name": "global",
                "class_name": "global",
                "file_path": file_path,
                "line_start": 0,
                "line_end": root_node.end_point[0],
                "called_by": {},
                "calls": {},
                "call_constraints": {},
            }

        for capture_name, nodes in captures.items():
            if capture_name in ["call.function"]:
                for node in nodes:
                    called_function_name = node.text.decode("utf-8")
                    call_line = node.start_point[0]

                    # Find the parent call expression
                    parent = node.parent
                    while parent and parent.type not in [
                        "member_call_expression",
                        "scoped_call_expression",
                        "function_call_expression",
                    ]:
                        parent = parent.parent

                    # ? class_context 对于寻找 id 应该没用，因为 id 的格式中没有 class_context
                    class_context = self._get_call_context(parent)

                    # ? call_class 只能说对于 this 调用的函数有用
                    caller_function_id = self._find_caller_function(
                        call_line, file_functions
                    )
                    # 如果找不到调用者函数，说明是在全局作用域
                    if not caller_function_id:
                        caller_function_id = global_context_id
                    caller_class = self.call_graph["functions"][
                        caller_function_id
                    ].get("class_name")

                    possible_called_ids = self._get_possible_called_ids(
                        file_path,
                        called_function_name,
                        class_context,
                        caller_class,
                    )

                    call_info = {
                        "line": call_line + 1,
                        "called_name": called_function_name,
                        "context": class_context,
                    }

                    if called_function_name == "gwslau_get_display_name":
                        print(possible_called_ids)

                    # Try to find the actual called function and record the call
                    for possible_id in possible_called_ids:
                        if possible_id in self.call_graph["functions"]:
                            self._record_call(
                                caller_function_id, possible_id, call_info
                            )
                            break
                    else:
                        # If no matching function found, record as unknown
                        self._record_call(
                            caller_function_id, called_function_name, call_info
                        )

    def analyze_file(self, file_path, mode="definition"):
        """分析单个文件，提取函数定义和调用关系"""
        try:
            with open(file_path, encoding="utf-8") as f:
                source_code = f.read()

            tree = self.parser.parse(bytes(source_code, "utf-8"))
            root_node = tree.root_node

            if mode == "definition":
                # 1. 提取所有函数定义
                self._extract_function_definitions(
                    root_node, file_path, source_code
                )
            elif mode == "call":
                # 2. 提取所有函数调用
                self._extract_function_calls(root_node, file_path)

            return True
        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
            return False

    def analyze_project(self, project_dir, file_extensions=None):
        """分析整个项目目录"""
        if file_extensions is None:
            file_extensions = [".php"]

        # 1. 提取所有函数定义
        for root, _, files in os.walk(project_dir):
            for file in files:
                if any(file.endswith(ext) for ext in file_extensions):
                    full_path = os.path.join(root, file)
                    self.analyze_file(full_path, mode="definition")

        # print(self.call_graph["functions"].keys())

        # 2. 提取所有函数调用
        for root, _, files in os.walk(project_dir):
            for file in files:
                if any(file.endswith(ext) for ext in file_extensions):
                    full_path = os.path.join(root, file)
                    self.analyze_file(full_path, mode="call")

        # 更新元数据
        self.call_graph["metadata"]["analyzed_time"] = (
            datetime.now().isoformat()
        )
        self.call_graph["metadata"]["project_name"] = os.path.basename(
            project_dir
        )

        return self.call_graph

    def save_to_file(self, output_file):
        """将调用关系图保存到JSON文件"""
        import json

        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(self.call_graph, f, ensure_ascii=False, indent=2)
            print(f"Call graph saved to {output_file}")
        except Exception as e:
            print(f"Error saving call graph to file: {e}")


if __name__ == "__main__":
    project_dir = Path("samples/login-as-users-1.4.2-r3186306")
    output_file = Path(f"./output/{project_dir.name}_call_graph.json")

    if len(sys.argv) > 1:
        project_dir = sys.argv[1]
    if len(sys.argv) > 2:
        output_file = sys.argv[2]

    if not os.path.exists(project_dir):
        print(f"错误: 目录 {project_dir} 不存在")
        sys.exit(1)

    print(f"开始分析项目: {project_dir}")
    print(f"输出文件: {output_file}")

    builder = CallGraphBuilder(lang="php")

    call_graph = builder.analyze_project(project_dir)

    builder.save_to_file(output_file)

    functions_count = len(call_graph["functions"])
    # print(call_graph["functions"])
    calls_count = sum(
        len(func_info["calls"])
        for func_info in call_graph["functions"].values()
    )

    print("\n分析完成:")
    print(f"- 发现函数数量: {functions_count}")
    print(f"- 发现函数调用关系: {calls_count}")
    print(f"- 结果已保存至: {output_file}")
