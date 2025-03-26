## 安装相关依赖
```bash
pip install tree-sitter
pip install tree-sitter-language-pack
pip install python-igraph
pip install graphviz
```

## 配置路径
更改 `run.py` 中的 `project_dir` 为需要分析的项目路径，for example:
```python
project_dir = Path(
    "/home/huhu/work/PremProtecter/samples/download-plugin_3159759"
)
output_file = Path(f"./output/{project_dir.name}_call_graph.json")
```

## 运行
```bash
python3 run.py
```
