## 安装相关依赖
```bash
pip install tree-sitter==0.25.2
pip install tree-sitter-language-pack==0.13.0
pip install python-igraph==1.0.0
pip install graphviz==0.21.0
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
