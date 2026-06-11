<p align="center">
  <img src="assets/logo.jpg" alt="ShellPulse Logo" width="120" height="120">
</p>

<h1 align="center">ShellPulse</h1>

<p align="center">
  <strong>Lightweight Terminal Command History Intelligent Analysis Engine</strong><br>
  轻量级终端命令历史智能分析引擎
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Zero_Dependencies-✓-success.svg" alt="Zero Deps">
  <img src="https://img.shields.io/badge/Shell-bash%20%7C%20zsh%20%7C%20fish-orange.svg" alt="Shells">
</p>

---

## 🎉 项目介绍 | Project Introduction

**ShellPulse** 是一个零外部依赖的轻量级终端命令历史智能分析引擎。它能自动导入你的 Bash、Zsh、Fish shell 历史记录，提供智能搜索、统计分析、效率评分、别名推荐等强大功能，帮助你优化终端工作流。

**ShellPulse** is a zero-dependency lightweight terminal command history intelligent analysis engine. It automatically imports your Bash, Zsh, and Fish shell history, providing smart search, statistical analysis, efficiency scoring, and alias recommendations to optimize your terminal workflow.

## ✨ 核心特性 | Core Features

- 🔍 **智能搜索** - 模糊匹配、正则搜索、时间范围过滤、目录过滤
- 📊 **统计分析** - 命令频率、Shell 分布、时段分析、失败命令追踪
- 🎯 **效率评分** - S/A/B/C/D 五级评分，多维度终端效率分析
- 💡 **别名推荐** - 自动识别高频长命令，生成最优别名建议
- 🔗 **模式发现** - 命令链分析、工作目录热力图、使用习惯洞察
- 📤 **多格式导出** - 支持 JSON/CSV/Markdown 格式导出
- 🎨 **彩色终端输出** - 美观的 ANSI 彩色显示，支持 `--no-color` 关闭
- 📦 **零外部依赖** - 纯 Python 标准库实现，无需安装任何第三方包
- 🗄️ **本地 SQLite** - 所有数据本地存储，保护隐私

## 🚀 快速开始 | Quick Start

### 安装 | Installation

```bash
# 使用 pip 安装
pip install git+https://github.com/gitstq/ShellPulse.git

# 或从源码安装
git clone https://github.com/gitstq/ShellPulse.git
cd ShellPulse
pip install -e .
```

### 基本使用 | Basic Usage

```bash
# 1. 导入 shell 历史记录
shellpulse import

# 2. 查看统计信息
shellpulse stats

# 3. 完整智能分析
shellpulse analyze

# 4. 搜索命令
shellpulse search 'git'

# 5. 获取别名建议
shellpulse alias

# 6. 查看命令洞察
shellpulse insight 'npm install'

# 7. 导出历史记录
shellpulse export --format json --output history.json
```

## 📖 详细使用指南 | Detailed Guide

### import - 导入历史记录

```bash
# 导入所有检测到的 shell 历史
shellpulse import

# 预览模式（不实际导入）
shellpulse import --dry-run

# 查看帮助
shellpulse import --help
```

自动检测并导入以下 shell 的历史记录：
- **Bash**: `~/.bash_history`
- **Zsh**: `~/.zsh_history`
- **Fish**: `~/.local/share/fish/fish_history`

### search - 智能搜索

```bash
# 基本搜索
shellpulse search 'docker'

# 限制结果数量
shellpulse search 'git' --limit 20

# 按时间过滤
shellpulse search 'npm' --since 7d    # 最近7天
shellpulse search 'pip' --since 2024-01-01

# 按 shell 过滤
shellpulse search 'pytest' --shell bash

# JSON 输出
shellpulse search 'vim' --json
```

### stats - 统计分析

```bash
# 查看完整统计
shellpulse stats

# JSON 输出（适合程序处理）
shellpulse stats --json
```

输出包含：总命令数、唯一命令数、Shell 分布、时段活跃度、Top 命令排行等。

### analyze - 智能分析

```bash
# 完整效率分析报告
shellpulse analyze

# JSON 输出
shellpulse analyze --json
```

分析报告包含：
- **效率评分** (S/A/B/C/D) - 综合多样性、成功率、速度、优化潜力
- **优化建议** - 别名推荐、错误模式、命令链合并、性能优化
- **使用模式** - 基础命令排行、常用命令链、工作目录热力图

### alias - 别名推荐

```bash
# 查看别名建议
shellpulse alias

# 调整最低使用次数阈值
shellpulse alias --min-count 3

# 导出到 shell 配置文件
shellpulse alias --export ~/.bashrc
```

### insight - 命令洞察

```bash
# 分析特定命令的使用情况
shellpulse insight 'git'
shellpulse insight 'docker'
shellpulse insight 'python'
```

输出：使用次数、成功率、平均耗时、变体列表、相似命令。

### export - 数据导出

```bash
# JSON 格式
shellpulse export --format json --output history.json

# CSV 格式
shellpulse export --format csv --output history.csv

# Markdown 格式
shellpulse export --format markdown --output history.md

# 带时间过滤
shellpulse export --since 30d --until 7d
```

## 💡 设计思路与迭代规划 | Design & Roadmap

### 设计理念

1. **零依赖** - 纯 Python 标准库，降低安装门槛
2. **隐私优先** - 所有数据本地 SQLite 存储，不上传任何信息
3. **渐进式分析** - 从简单统计到深度洞察，按需使用
4. **Shell 无关** - 支持 Bash/Zsh/Fish，未来可扩展更多 shell

### 迭代规划

- [ ] v1.1: 交互式命令浏览器（fzf 风格）
- [ ] v1.2: 实时命令记录（hook 模式）
- [ ] v1.3: 云同步支持（可选加密同步）
- [ ] v1.4: AI 命令补全建议
- [ ] v2.0: Web 仪表盘

## 📦 打包与部署 | Packaging

```bash
# 构建
python -m build

# 安装
pip install dist/shellpulse-*.whl

# 或使用 setup.py
python setup.py install
```

## 🤝 贡献指南 | Contributing

欢迎贡献！请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解详情。

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'feat: add amazing feature'`)
4. 推送分支 (`git push origin feature/amazing-feature`)
5. 发起 Pull Request

## 📄 开源协议 | License

本项目基于 [MIT License](LICENSE) 开源。

## 🌟 灵感来源 | Inspiration

本项目灵感来源于 [atuin](https://github.com/atuinsh/atuin) 的 Shell 历史增强理念，但采用完全不同的技术路线：
- **atuin**: Rust 实现，需要编译安装，依赖服务端同步
- **ShellPulse**: 纯 Python 实现，零依赖，完全本地化，专注智能分析

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
