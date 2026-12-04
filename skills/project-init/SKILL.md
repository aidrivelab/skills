---
name: project-init
display_name: 多 Agent 项目初始化
display_name_en: Multi-Agent Project Initialization
description: Use when initializing a project, scaffolding multi-agent governance, isolating agent workspaces, or preventing missing commits and dirty-worktree false positives.
description_zh: 用于初始化项目、搭建多 Agent 协作规范、隔离 Agent 工作区，并防止依赖漏提交和脏目录假验收。
description_en: Initialize multi-agent project governance, isolate agent worktrees, and verify committed snapshots before delivery.
examples_zh:
  - 初始化当前项目的多 Agent 协作规范
  - 为项目生成治理宪章、任务看板和架构决策模板
  - 解决多个 Agent 共用目录导致的漏提交和假绿灯问题
examples_en:
  - Initialize multi-agent project governance
  - Generate governance charter and task board
  - Prevent missing commits and false positives
version: 1.0.0
license: MIT
metadata:
  author: AIDriveLab
  website: https://www.pcfox.cn
  category: 开发工具
  tags: [项目管理, 协作, 开发流程, 治理]
---

# 多 Agent 项目初始化

## 核心功能

为多 Agent 协作项目提供标准化的初始化模板和治理框架，解决 Agent 协作中的常见问题。

## 解决的问题

1. **漏提交问题**：Agent 工作在不同目录，忘记提交关键文件
2. **假验收问题**：本地测试通过，但未提交的更改被忽略
3. **协作混乱**：多个 Agent 没有统一的规范和沟通机制
4. **依赖管理**：项目依赖未正确记录和提交

## 提供的内容

### 1. 治理框架
- 项目宪章（目标、范围、职责）
- 协作规范（沟通、提交、验收流程）
- 决策记录模板

### 2. 开发工具
- Git 工作流配置
- 依赖管理模板
- 测试和验证脚本

### 3. 文档模板
- README 模板
- 开发指南
- API 文档模板

## 工作流程

1. **项目初始化**：创建标准目录结构和配置文件
2. **治理设置**：定义项目规则和协作方式
3. **工具配置**：设置开发工具和工作流
4. **验证测试**：确保所有配置正确工作

## 使用场景

- 新项目启动，需要多 Agent 协作
- 现有项目引入新的 Agent 成员
- 标准化团队开发流程
- 提高项目质量和可维护性

## 技术特点

- 基于实际 Agent 协作经验
- 灵活的模板系统
- 跨平台兼容
- 与主流开发工具集成

## 安装使用

详见 GitHub 仓库：https://github.com/aidrivelab/skills/tree/main/skills/project-init

---

**版本**: 1.0.0  
**许可证**: MIT  
**维护者**: AIDriveLab
