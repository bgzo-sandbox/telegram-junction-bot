# 项目设计

## 前置要求：设计原则

1. 目标：给后续 agent 提供「可执行、可验证、可迭代」的上下文。
2. 要求：先做最小可用版本（MVP），不要过度设计；所有章节都要能直接映射为任务。

## 项目背景

这是一个 Telegram 频道消息跟踪器，旨在帮助用户高效地跟踪和管理他们感兴趣的 Telegram 频道的消息。通过这个项目，用户可以轻松地获取最新的频道消息，并且能够更好地组织和存储这些信息。

## 怎么做

Coincidentally, channel messages are uniquely named using numbers. Knowing the `id_new` of the latest message and the `id_old` of the last message, `id_new - id_old` represents the channel's messages within that time period.

Therefore, the key question becomes how to obtain the ID of the latest message from the channel. This question was raised in 2023: https://stackoverflow.com/questions/75516182/how-to-get-last-message-id-from-telegram-channel, and I'm using this project to answer it.

Currently, the API must be client-side, not bot-side, because bots have limitations (https://core.telegram.org/bots/api, unable to access messages from unjoined channels).

## 当前实现约束补充

- 入口参数优先级为 CLI 参数优先，未传入时再回退到默认值。
- `--channels-config` 与 `--secret-config` 已参数化，且必须通过 CLI 显式传入。
- `--session-name` 已支持路径形式，且可通过别名 `--session-path` 传入。
- `--session-path` 在路径模式下会转换为绝对路径；传目录时自动拼接 `default_session`。
- CLI 入口负责把数据库路径、session name、刷新间隔、日志路径统一传入主流程，避免硬编码散落在多个模块。
- `--refresh` 的语义是只刷新数据库，不发送通知消息。
- 当 `TARGET_USER` 未配置时，程序允许继续刷新数据库，但必须跳过通知发送。
- `TARGET_ADMIN_LIST` 用于管理员命令和告警接收方配置；启动时必须通过列表结构校验，非法值需快速失败并给出清晰错误。
- 非 `--refresh` 模式下，索引轮询与 Bot 命令轮询并行执行；命令处理仅对管理员开放。
- `/status` 数据来源统一走数据库，展示已索引频道数量与最近一次索引时间。
- 日报按服务器本地时间触发（固定每天 `00:00`），避免额外时区配置复杂度。
- `/add` 负责“校验频道可访问 + 写库 + 末尾追加配置”；`/remove` 仅删库不改配置文件。
- 机器人启动后需自动注册命令菜单，降低管理员手动输入命令成本。
- 发布路径采用 Poetry 构建并产出 tg_junction 包。
- 常驻部署路径采用 systemd，配置通过 EnvironmentFile 注入。
- 文档需要和 CLI 同步更新，至少包含 README 的 Usage、实施计划进度和项目记忆文档中的关键结构说明。

