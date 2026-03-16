# 项目架构

## 前置要求：项目结构与含义

架构需要对项目的整体结构进行说明，明确每个文件夹和文件的作用，以及它们之间的关系。以下是项目的部分架构设计，要求有：

1) 通过 Tree 结构展示每个文件的作用。
2) 每个文件的作用要清晰、具体，最好列出调用结构。

## 项目结构

```shell
.
├── debug_local.session
├── demo # 项目最初原型，调研目录，现在仅仅存档，无用
├── demo.db # 数据库
├── docs # 项目文档
│   ├── implementation-plans # 实施步骤
│   └── memories # 项目设计、架构、技术栈等相关文档
│       ├── architecture.md # 项目架构设计文档
│       ├── design.md # 项目设计文档
│       └── tech-stack.md # 技术栈选择与规范文档
├── LICENCE
├── out.log # 输出日志
├── README.md # 项目说明文档
└── src # 代码文件
    ├── client # 机器人注册、消息监听等相关代码
    │   ├── bot.py
    │   ├── channel_monitor.py
    │   └──__init__.py
    ├── config # 配置文件夹，包含机器人配置、密钥等相关文件
    │   ├── channels.yaml
    │   ├── config.py
    │   ├── __init__.py
    │   ├── secert.yaml
    │   └── secert.yaml.bak
    └── telegram_index.py # 机器人核心逻辑文件，包含消息处理、数据库交互等核心功能
```

