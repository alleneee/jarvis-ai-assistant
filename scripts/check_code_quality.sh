#!/bin/bash
# 代码质量检查脚本

set -e

echo "📊 Jarvis 代码质量检查"
echo "======================="
echo ""

# 检查 Python 文件统计
echo "📁 项目文件统计："
echo "  Python 文件数: $(find app -name '*.py' | wc -l)"
echo "  测试文件数: $(find tests -name 'test_*.py' | wc -l)"
echo "  总代码行数: $(find app -name '*.py' -exec wc -l {} + | tail -1 | awk '{print $1}')"
echo ""

# 检查方法长度
echo "📏 检查方法长度（SOLID 原则：≤50 行）："
python3 << 'EOF'
import ast
import os
from pathlib import Path

max_lines = 50
violations = []

for py_file in Path("app").rglob("*.py"):
    with open(py_file, "r") as f:
        try:
            tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # 计算函数行数
                    if hasattr(node, 'end_lineno') and hasattr(node, 'lineno'):
                        lines = node.end_lineno - node.lineno + 1
                        if lines > max_lines:
                            violations.append((str(py_file), node.name, lines))
        except SyntaxError:
            pass

if violations:
    print(f"  ❌ 发现 {len(violations)} 个方法超过 {max_lines} 行：")
    for file, method, lines in violations[:5]:
        print(f"     - {file}:{method} ({lines} 行)")
else:
    print(f"  ✅ 所有方法都 ≤{max_lines} 行")
EOF
echo ""

# 检查类长度
echo "📦 检查类长度（SOLID 原则：≤1000 行）："
python3 << 'EOF'
import ast
from pathlib import Path

max_lines = 1000
violations = []

for py_file in Path("app").rglob("*.py"):
    with open(py_file, "r") as f:
        try:
            tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if hasattr(node, 'end_lineno') and hasattr(node, 'lineno'):
                        lines = node.end_lineno - node.lineno + 1
                        if lines > max_lines:
                            violations.append((str(py_file), node.name, lines))
        except SyntaxError:
            pass

if violations:
    print(f"  ❌ 发现 {len(violations)} 个类超过 {max_lines} 行：")
    for file, cls, lines in violations:
        print(f"     - {file}:{cls} ({lines} 行)")
else:
    print(f"  ✅ 所有类都 ≤{max_lines} 行")
EOF
echo ""

# 检查类型提示覆盖率
echo "🔍 检查类型提示覆盖率："
python3 << 'EOF'
import ast
from pathlib import Path

total_funcs = 0
typed_funcs = 0

for py_file in Path("app").rglob("*.py"):
    with open(py_file, "r") as f:
        try:
            tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    # 排除 __init__.py 的函数
                    if "__init__.py" in str(py_file):
                        continue
                    total_funcs += 1
                    # 检查是否有返回类型提示
                    if node.returns is not None:
                        typed_funcs += 1
        except SyntaxError:
            pass

if total_funcs > 0:
    coverage = (typed_funcs / total_funcs) * 100
    print(f"  类型提示覆盖率: {coverage:.1f}% ({typed_funcs}/{total_funcs})")
    if coverage >= 90:
        print("  ✅ 优秀")
    elif coverage >= 70:
        print("  ⚠️  良好")
    else:
        print("  ❌ 需要改进")
else:
    print("  ℹ️  没有找到函数")
EOF
echo ""

# 检查 docstring 覆盖率
echo "📝 检查 docstring 覆盖率："
python3 << 'EOF'
import ast
from pathlib import Path

total_items = 0
documented_items = 0

for py_file in Path("app").rglob("*.py"):
    if "__init__.py" in str(py_file):
        continue
    with open(py_file, "r") as f:
        try:
            tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    total_items += 1
                    docstring = ast.get_docstring(node)
                    if docstring:
                        documented_items += 1
        except SyntaxError:
            pass

if total_items > 0:
    coverage = (documented_items / total_items) * 100
    print(f"  Docstring 覆盖率: {coverage:.1f}% ({documented_items}/{total_items})")
    if coverage >= 80:
        print("  ✅ 优秀")
    elif coverage >= 60:
        print("  ⚠️  良好")
    else:
        print("  ❌ 需要改进")
else:
    print("  ℹ️  没有找到项目")
EOF
echo ""

# 总结
echo "✅ 代码质量检查完成！"
echo ""
echo "💡 提示："
echo "  - 运行 'make format' 进行代码格式化"
echo "  - 运行 'make lint' 进行代码检查"
echo "  - 运行 'make typecheck' 进行类型检查"
echo "  - 运行 'make test' 运行测试"
