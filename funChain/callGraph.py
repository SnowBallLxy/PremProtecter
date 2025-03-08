import os
from datetime import datetime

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
        """设置Tree-sitter解析器"""
        tree_sitter_parser = get_parser(self.lang)
        tree_sitter_language = get_language(self.lang)

        return tree_sitter_parser, tree_sitter_language

    def analyze_file(self, file_path):
        """分析单个文件，提取函数定义和调用关系"""
        try:
            with open(file_path, encoding="utf-8") as f:
                source_code = f.read()

            tree = self.parser.parse(bytes(source_code, "utf-8"))
            root_node = tree.root_node

            # 1. 提取所有函数定义
            self._extract_function_definitions(
                root_node, file_path, source_code
            )

            # 2. 提取所有函数调用
            self._extract_function_calls(root_node, file_path, source_code)

            return True
        except Exception as e:
            print(f"Error analyzing {file_path}: {e}")
            return False

    def analyze_project(self, project_dir, file_extensions=None):
        """分析整个项目目录"""
        if file_extensions is None:
            file_extensions = [".php"]

        for root, _, files in os.walk(project_dir):
            for file in files:
                if any(file.endswith(ext) for ext in file_extensions):
                    full_path = os.path.join(root, file)
                    self.analyze_file(full_path)

        # 更新元数据
        self.call_graph["metadata"]["analyzed_time"] = (
            datetime.now().isoformat()
        )
        self.call_graph["metadata"]["project_name"] = os.path.basename(
            project_dir
        )

        return self.call_graph

    def _extract_function_definitions(self, root_node, file_path, source_code):
        """提取文件中的所有函数定义"""
        # PHP函数定义查询
        with open("./query/function.scm") as f:
            query_string = f.read()

        query = self.language.query(query_string)
        captures = query.captures(root_node)

        function_defs = {}
        class_defs = {}

        # 首先收集所有类定义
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

        # 然后处理所有函数定义
        for capture_name, nodes in captures.items():
            if capture_name == "definition.function":
                for node in nodes:
                    name_node = node.child_by_field_name("name")
                    if name_node:
                        # 提取函数名
                        function_name = source_code[
                            name_node.start_byte : name_node.end_byte
                        ]
                        print(f"Function Name: {function_name}")

                        # 检查是否是类方法
                        class_context = ""
                        parent = node.parent
                        while parent:
                            if parent in class_defs.values():
                                for (
                                    class_name,
                                    class_node,
                                ) in class_defs.items():
                                    if parent == class_node:
                                        class_context = class_name
                                        break
                                break
                            parent = parent.parent

                        # 构建全局唯一函数ID
                        if class_context:
                            function_id = (
                                f"{file_path}:{class_context}::{function_name}"
                            )
                            display_name = f"{class_context}::{function_name}"
                        else:
                            function_id = f"{file_path}:{function_name}"
                            display_name = function_name

                        # 创建函数记录
                        function_info = {
                            "id": function_id,
                            "name": display_name,
                            "function_name": function_name,
                            # "function_body": node.text.decode(
                            #     "utf-8", errors="replace"
                            # )
                            # if node.text
                            # else "",
                            "class_name": class_context
                            if class_context
                            else None,
                            "file_path": file_path,
                            "line_start": node.start_point[0],  # 0-based行号
                            "line_end": node.end_point[0],
                            "called_by": {},
                            "calls": {},
                            "call_constraints": {},
                        }

                    self.call_graph["functions"][function_id] = function_info
                    function_defs[function_id] = node

    def _extract_function_calls(self, root_node, file_path, source_code):
        """提取文件中的所有函数调用关系"""
        print(f"\nAnalyzing function calls in file: {file_path}")

        # 加载函数调用查询
        with open("./query/call.scm") as f:
            query_string = f.read()

        print("Query string loaded:", query_string)

        query = self.language.query(query_string)
        captures = query.captures(root_node)

        print(f"Total captures found: {len(captures)}")
        print("Capture types:", set(capture for capture in captures.keys()))

        # 获取当前文件中的所有函数定义
        file_functions = {
            func_id: func_info
            for func_id, func_info in self.call_graph["functions"].items()
            if func_info["file_path"] == file_path
        }

        print(f"Functions defined in this file: {len(file_functions)}")
        for func_id, func_info in file_functions.items():
            print(
                f"- {func_info['name']} (lines {func_info['line_start']}-{func_info['line_end']})"
            )

        # 处理所有函数调用
        call_count = 0
        for capture_name, nodes in captures.items():
            print(f"\nProcessing capture: {capture_name}")
            if capture_name in ["call.function"]:
                for node in nodes:
                    # 获取被调用的函数名
                    called_function_name = node.text.decode("utf-8")
                    print(
                        f"Found function call: {called_function_name} at line {node.start_point[0] + 1}"
                    )

                    # 获取调用位置的行号
                    call_line = node.start_point[0]

                    # 检查是否是方法调用（有对象）
                    parent = node.parent
                    while parent and parent.type not in [
                        "member_call_expression",
                        "scoped_call_expression",
                        "function_call_expression",
                    ]:
                        parent = parent.parent

                    class_context = None
                    if parent:
                        # 成员方法调用：$object->method(arg1, arg2)
                        if parent.type == "member_call_expression":
                            # 获取 object 节点
                            object_node = parent.child_by_field_name("object")
                            if object_node:
                                class_context = object_node.text.decode("utf-8")
                        # 静态方法调用：$class::method(arg1, arg2)
                        elif parent.type == "scoped_call_expression":
                            scope_node = parent.child_by_field_name("scope")
                            if scope_node:
                                class_context = scope_node.text.decode("utf-8")

                    if class_context:
                        print(f"Call context: {class_context}")

                    # 遍历当前文件中的函数定义，判断当前调用属于哪个函数（通过调用行号 call_line 判断）。
                    # 如果调用不在任何函数中，则认为它是全局调用。
                    caller_function_id = None
                    for func_id, func_info in file_functions.items():
                        if (
                            func_info["line_start"]
                            <= call_line
                            <= func_info["line_end"]
                        ):
                            caller_function_id = func_id
                            print(f"Found caller: {func_info['name']}")
                            break

                    if not caller_function_id:
                        print("Call is not inside any function (global scope)")
                        continue

                    # 构建被调用函数的可能ID
                    """
                    根据调用的上下文，构建被调用函数的可能标识符：
                    1. 普通函数: file_path:function_name
                    2. 类方法（对象调用）: file_path:class_name::method_name
                    3. 同类内部方法: file_path:caller_class::method_name
                    """
                    possible_called_ids = []

                    # 1. 如果是方法调用，尝试构建类方法ID
                    if class_context:
                        possible_called_ids.append(
                            f"{file_path}:{class_context}::{called_function_name}"
                        )

                    # 2. 尝试构建普通函数ID
                    possible_called_ids.append(
                        f"{file_path}:{called_function_name}"
                    )

                    # 3. 如果调用者在类中，可能是调用同类的其他方法
                    caller_class = self.call_graph["functions"][
                        caller_function_id
                    ].get("class_name")
                    if caller_class:
                        possible_called_ids.append(
                            f"{file_path}:{caller_class}::{called_function_name}"
                        )

                    # 记录调用关系
                    caller = self.call_graph["functions"][caller_function_id]

                    # 创建调用记录
                    call_info = {
                        "line": call_line + 1,  # 转为1-based行号
                        "called_name": called_function_name,
                        "context": class_context,
                    }

                    # 检查是否能找到确切的被调用函数
                    called_function_id = None
                    for possible_id in possible_called_ids:
                        if possible_id in self.call_graph["functions"]:
                            called_function_id = possible_id
                            break

                    # 如果找到了确切的被调用函数，记录双向关系
                    if called_function_id:
                        # 在调用者的"calls"中添加被调用函数
                        if called_function_id not in caller["calls"]:
                            caller["calls"][called_function_id] = []
                        caller["calls"][called_function_id].append(call_info)

                        # 在被调用函数的"called_by"中添加调用者
                        called = self.call_graph["functions"][
                            called_function_id
                        ]
                        if caller_function_id not in called["called_by"]:
                            called["called_by"][caller_function_id] = []
                        called["called_by"][caller_function_id].append(
                            call_info
                        )
                    else:
                        # 未找到确切函数，仍记录调用信息
                        unknown_id = f"unknown:{called_function_name}"
                        if unknown_id not in caller["calls"]:
                            caller["calls"][unknown_id] = []
                        caller["calls"][unknown_id].append(call_info)

                    call_count += 1

        print(f"\nTotal function calls processed: {call_count}")

    def save_to_file(self, output_file):
        """将调用关系图保存到JSON文件"""
        import json

        try:
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(self.call_graph, f, ensure_ascii=False, indent=2)
            print(f"Call graph saved to {output_file}")
        except Exception as e:
            print(f"Error saving call graph to file: {e}")


# 示例使用
if __name__ == "__main__":
    import os
    import sys

    # 默认分析目录
    project_dir = (
        "/home/huhu/work/PremProtecter/json-api-user_2993112/controllers"
    )
    output_file = "./output/call_graph.json"

    # 允许命令行参数覆盖
    if len(sys.argv) > 1:
        project_dir = sys.argv[1]
    if len(sys.argv) > 2:
        output_file = sys.argv[2]

    # 确保目录存在
    if not os.path.exists(project_dir):
        print(f"错误: 目录 {project_dir} 不存在")
        sys.exit(1)

    print(f"开始分析项目: {project_dir}")
    print(f"输出文件: {output_file}")

    # 创建调用图构建器
    builder = CallGraphBuilder(lang="php")

    # 分析项目
    call_graph = builder.analyze_project(project_dir)

    # 保存结果
    builder.save_to_file(output_file)

    # 打印简单统计信息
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
