# tasklite

[![CI](https://github.com/jeremy1717/tasklite/actions/workflows/ci.yml/badge.svg)](https://github.com/jeremy1717/tasklite/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> 极简、零依赖的命令行待办事项管理工具。

[English](README.md) | 简体中文

`tasklite` 把待办清单保存在一个 JSON 文件里，用几条命令就能添加、完成和清理任务——不需要账号、不需要同步、没有任何第三方依赖。

## 特性

- **零依赖**：只用 Python 标准库，装有 Python 3.10 及以上版本即可运行。
- **命令简单**：`add`、`list`、`done`、`reopen`、`remove`、`clear`。
- **优先级与筛选**：支持 `low` / `medium` / `high` 三档优先级，可按状态或优先级筛选。
- **对脚本友好**：`list --json` 输出机器可读的 JSON，退出码含义清晰。
- **存储安全**：原子写入，数据文件人眼可读。
- **该有颜色时有颜色**：在终端中彩色显示，同时遵循 [`NO_COLOR`](https://no-color.org/) 与 `--no-color`。
- **跨平台且有测试**：完整的单元测试，CI 覆盖 Linux、macOS 和 Windows。

## 安装

### 从源码安装

```bash
git clone https://github.com/jeremy1717/tasklite.git
cd tasklite
python -m pip install -e .
```

也可以不安装，直接在克隆下来的目录里运行：

```bash
python -m tasklite --help
```

环境要求：Python 3.10 或更高版本。

## 快速开始

```console
$ tasklite add "写周报" --priority high
Added task #1: 写周报 [high]
$ tasklite add "买牛奶"
Added task #2: 买牛奶 [medium]
$ tasklite add "读一本书" --priority low
Added task #3: 读一本书 [low]
$ tasklite done 2
Completed task #2: 买牛奶
$ tasklite list
[ ] #1  写周报  (high, created 2026-12-30)
[ ] #3  读一本书  (low, created 2026-12-30)

2 pending tasks, 1 done
$ tasklite list --all
[ ] #1  写周报  (high, created 2026-12-30)
[x] #2  买牛奶  (medium, done 2026-12-30)
[ ] #3  读一本书  (low, created 2026-12-30)

2 pending tasks, 1 done
```

## 用法

```text
tasklite [--version] [--file PATH] [--no-color] <command> ...
```

| 命令 | 说明 |
| --- | --- |
| `tasklite add TITLE... [-p PRIORITY]` | 添加任务。优先级可选 `low`、`medium`（默认）或 `high`。 |
| `tasklite list [-a \| -d] [-p PRIORITY] [--json]` | 默认列出待办任务。`-a/--all` 包含已完成任务，`-d/--done` 只看已完成任务。 |
| `tasklite done ID` | 把任务标记为已完成。 |
| `tasklite reopen ID` | 把已完成的任务重新改为待办。 |
| `tasklite remove ID` | 删除指定任务。 |
| `tasklite clear` | 删除所有已完成的任务。 |

全局选项：

| 选项 | 说明 |
| --- | --- |
| `--file PATH` | 使用指定的任务数据库文件，而不是默认位置。 |
| `--no-color` | 关闭彩色输出。 |
| `--version` | 打印版本号并退出。 |

### 示例

```bash
# 添加一个高优先级任务
tasklite add "发布新版本" --priority high

# 只看高优先级的待办任务，并以 JSON 输出
tasklite list --priority high --json

# 完成 3 号任务，并清理所有已完成任务
tasklite done 3
tasklite clear
```

## 数据存储

任务以一个小型 JSON 文档（`tasks.json`）保存在当前用户的数据目录中：

| 平台 | 默认位置 |
| --- | --- |
| Windows | `%APPDATA%\tasklite\tasks.json` |
| macOS | `~/Library/Application Support/tasklite/tasks.json` |
| Linux | `$XDG_DATA_HOME/tasklite/tasks.json`（未设置时为 `~/.local/share/tasklite/tasks.json`） |

可以通过以下任意一种方式修改位置（优先级从高到低）：

- `--file PATH` —— 命令行参数，优先级最高。
- `TASKLITE_FILE` —— 直接指定数据库文件的完整路径。
- `TASKLITE_HOME` —— 存放 `tasks.json` 的目录。

## 项目结构

```text
tasklite/
├── .github/              # CI 工作流、Issue 表单、PR 模板、Dependabot
├── tasklite/             # Python 包
│   ├── __init__.py       # 版本信息
│   ├── __main__.py       # `python -m tasklite` 入口
│   ├── cli.py            # 参数解析、命令处理与输出格式化
│   ├── manager.py        # 任务操作与筛选
│   ├── models.py         # Task 数据类与序列化
│   └── storage.py        # 原子化 JSON 存储
├── tests/                # unittest 测试套件（同样兼容 pytest）
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
└── README.md
```

## 开发

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
python -m pip install -e ".[dev]"

python -m unittest discover -v   # 或者：python -m pytest
```

参与贡献前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

[MIT](LICENSE) © 2026 Jack Mart
