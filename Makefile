.PHONY: help install dev run test lint format typecheck clean

help: ## 显示帮助信息
	@echo "可用命令："
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2}'

install: ## 安装依赖
	uv pip install -e .

dev: ## 安装开发依赖
	uv pip install -e ".[dev]"

run: ## 运行开发服务器
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test: ## 运行测试
	pytest -v

test-cov: ## 运行测试并生成覆盖率报告
	pytest --cov=app --cov-report=html --cov-report=term-missing

lint: ## 代码检查
	ruff check .

format: ## 代码格式化
	ruff format .
	ruff check --fix .

typecheck: ## 类型检查
	mypy app

check: format lint typecheck test ## 运行所有检查

clean: ## 清理临时文件
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name ".ruff_cache" -exec rm -rf {} +
	rm -rf htmlcov/
	rm -f .coverage
