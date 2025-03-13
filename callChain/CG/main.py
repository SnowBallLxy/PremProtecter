#!/usr/bin/env python3
import os
import sys
from pathlib import Path

from .call_graph_builder import CallGraphBuilder


def main():
    project_dir = Path("samples/login-as-users-1.4.2-r3186306")
    output_dir = Path("./callChain/output")
    output_file = output_dir / f"{project_dir.name}_call_graph.json"

    # Process command line arguments
    if len(sys.argv) > 1:
        project_dir = Path(sys.argv[1])
    if len(sys.argv) > 2:
        output_file = Path(sys.argv[2])

    if not os.path.exists(project_dir):
        print(f"错误: 目录 {project_dir} 不存在")
        sys.exit(1)

    # Create output directory if it doesn't exist
    os.makedirs(output_dir, exist_ok=True)

    print(f"开始分析项目: {project_dir}")
    print(f"输出文件: {output_file}")

    builder = CallGraphBuilder(lang="php")
    call_graph = builder.analyze_project(project_dir)
    builder.save_to_file(output_file)

    functions_count = len(call_graph["functions"])
    calls_count = sum(
        len(func_info["calls"])
        for func_info in call_graph["functions"].values()
    )

    print("\n分析完成:")
    print(f"- 发现函数数量: {functions_count}")
    print(f"- 发现函数调用关系: {calls_count}")
    print(f"- 结果已保存至: {output_file}")


if __name__ == "__main__":
    main()
