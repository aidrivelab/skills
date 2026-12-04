#!/bin/bash
# 项目初始化脚本

echo "== 初始化多Agent项目..."

# 检查必要工具
if ! command -v git &> /dev/null; then
    echo "[ERROR] Git未安装"
    exit 1
fi

# 创建标准目录结构
mkdir -p .claude/worktrees
mkdir -p docs/decisions
mkdir -p docs/review
mkdir -p templates

echo "[OK] 目录结构创建完成"
echo ""
echo "下一步:"
echo "1. 阅读AGENTS.md了解协作规范"
echo "2. 配置项目宪章和任务看板"
echo "3. 设置Agent工作树隔离"
