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
├── pyproject.toml # Poetry 打包与依赖管理配置
├── README.md # 项目说明文档
├── tests # CLI 与核心路径测试
├── deploy # 部署相关文件
│   └── systemd
│       ├── tg_junction.service # systemd 服务模板
│       └── tg_junction.env.example # systemd 环境变量示例
└── src # 代码文件
    ├── client # 机器人注册、消息监听等相关代码
    │   ├── bot.py
    │   ├── channel_monitor.py
    │   └──__init__.py
    ├── config # 配置文件夹，包含机器人配置、密钥等相关文件
    │   ├── channels.yaml
    │   ├── config.py
    │   ├── __init__.py
    │   ├── secret.yaml
    │   └── secret.bak.yaml
    ├── telegram_index.py # 兼容旧入口，转发到 tg_junction.cli
    └── tg_junction # 打包后的主包
        ├── __init__.py
        └── cli.py # click CLI 主入口，负责参数解析、日志初始化、数据库与轮询调度
```

## 当前入口结构

- `src/tg_junction/cli.py` 负责 CLI 参数解析、日志文件初始化、数据库连接创建、刷新模式与轮询模式切换。
- `src/telegram_index.py` 保留为兼容入口，内部转发到 `tg_junction.cli`。
- `src/client/channel_monitor.py` 负责使用可配置 session name 拉取频道最新消息 ID。
- `src/client/bot.py` 负责消息发送，不再在导入时隐式初始化全局日志。
- `tests/test_cli.py` 负责验证 help、version、参数透传、互斥校验与日志路径展开逻辑。
- `secret.yaml` 支持 `TARGET_ADMIN_LIST` 管理员列表配置，启动阶段会执行类型校验并在非法时直接失败。
- `src/client/bot.py` 已接入管理员命令处理：`/start`、`/version`、`/status`。
- `src/client/bot.py` 支持管理员 `/add`、`/remove` 命令：动态增删频道。
- 命令轮询启动时会调用 Telegram `setMyCommands`，自动展示命令菜单。
- `channel_lastest_id` 表新增 `updated_at` 字段，用于状态查询最近索引时间（兼容旧库自动补列）。
- CLI 主流程新增日报协程：按服务器本地时间每天 `00:00` 广播上一日索引增量与发送失败率。
- `/add` 成功后仅在 `channels.yaml` 文件末尾追加一行频道配置，避免全量重写。

