[![Contributors](https://img.shields.io/github/contributors/bgzo-sandbox/telegram-junction-bot.svg?style=for-the-badge)](https://github.com/bgzo-sandbox/telegram-junction-bot/graphs/contributors)
[![Forks](https://img.shields.io/github/forks/bgzo-sandbox/telegram-junction-bot.svg?style=for-the-badge)](https://github.com/bgzo-sandbox/telegram-junction-bot/network/members)
[![Stargazers](https://img.shields.io/github/stars/bgzo-sandbox/telegram-junction-bot.svg?style=for-the-badge)](https://github.com/bgzo-sandbox/telegram-junction-bot/stargazers)
[![Issues](https://img.shields.io/github/issues/bgzo-sandbox/telegram-junction-bot.svg?style=for-the-badge)](https://github.com/bgzo-sandbox/telegram-junction-bot/issues)
[![Licence](https://img.shields.io/github/license/bgzo-sandbox/telegram-junction-bot.svg?style=for-the-badge)](https://github.com/bgzo-sandbox/telegram-junction-bot/blob/template/LICENCE)
[![Telegram](https://img.shields.io/badge/-telegram-black.svg?style=for-the-badge&logo=telegram&colorB=555)](https://t.me/imbGZo)

# A Message Notifications Bot for Subscribe Channel 

This telegram bot is a replacement for @junction_bot.

Check what channels I was following via: https://github.com/bgzo-sandbox/telegram-junction-bot/blob/main/config/channels.yaml

> [!NOTE]
> The initial intention behind this project was to provide an open-source alternative to `@junction_bot`. Currently, the project is essentially a toy, as it only implements message notifications and completely lacks any secondary message processing logic (including message copying, etc.).


## Why

As a long-time Telegram user with countless channels, you have limited time and energy. You dislike RSSHUB's RSS subscription service because you might miss messages, and the content display isn't as intuitive as Telegram's.

Therefore, this project was born. It allows you to follow channels and receive updates in a more efficient way, ensuring you never miss important messages while enjoying a better user experience.

## Getting Started

### Package and Install (Poetry)

```shell
poetry install
poetry build
```

After installation, the CLI command is:

```shell
tg_junction --help
```

### Run with systemd

Copy service template and env file:

```shell
sudo mkdir -p /etc/tg_junction
sudo cp deploy/systemd/tg_junction.service /etc/systemd/system/
sudo cp deploy/systemd/tg_junction.env.example /etc/tg_junction/tg_junction.env
```

Edit config values in /etc/tg_junction/tg_junction.env, then:

```shell
sudo systemctl daemon-reload
sudo systemctl enable --now tg_junction
sudo systemctl status tg_junction
```

```shell
journalctl -u tg_junction -f
```

## Usage

Run help:

```shell
/home/bgzo/workspaces/playground/telegram-index/.venv/bin/python src/telegram_index.py --help
```

Refresh database once and exit:

```shell
/home/bgzo/workspaces/playground/telegram-index/.venv/bin/python src/telegram_index.py \
  --channels-config ./src/config/channels.yaml \
  --secret-config ./src/config/secret.yaml \
  --refresh
```

`--refresh` 只刷新数据库中的最新消息 ID，不发送 Telegram 通知。

Start with custom database, session and interval:

```shell
/home/bgzo/workspaces/playground/telegram-index/.venv/bin/python src/telegram_index.py \
  --channels-config ./src/config/channels.yaml \
  --secret-config ./src/config/secret.yaml \
  --db-path ./runtime/data.db \
  --session-path ./runtime/sessions/prod_session \
  --refresh-interval 15 \
  --log-path ./logs/YYYYMMDD.log
```

Skip startup refresh and use existing database directly:

```shell
/home/bgzo/workspaces/playground/telegram-index/.venv/bin/python src/telegram_index.py --no-refresh
```

`--channels-config` 和 `--secret-config` 是必填参数。

If `TARGET_USER` is not configured, the program will still refresh the database,
but it will skip sending Telegram notifications.

`TARGET_ADMIN_LIST` 用于声明管理员用户 ID 列表（支持整数与纯数字字符串）。
该列表用于后续管理员命令鉴权和系统告警推送，建议至少配置 1 个管理员。

Available options:

- `--channels-config`: 频道配置文件路径（YAML，必填）
- `--secret-config`: 密钥配置文件路径（YAML，必填）
- `--db-path`: SQLite 数据库文件路径，默认 `./data.db`
- `--session-name` / `--session-path`: Telegram 会话名称或路径，默认 `default_session`
- `--refresh-interval`: 轮询刷新间隔，单位分钟，默认 `60`
- `--log-path`: 日志文件路径，支持 `YYYYMMDD` 占位符，默认 `./logs/YYYYMMDD.log`
- `--refresh`: 执行一次索引刷新后退出
- `--no-refresh`: 跳过启动阶段的初始化刷新
- `--version`: 显示版本信息
- `--help`: 显示帮助信息

### Admin Commands

在正常轮询模式（非 `--refresh`）下，程序会同时启动 Bot 命令轮询。
仅 `TARGET_ADMIN_LIST` 中的管理员可以执行以下命令：

- `/start`: 检测服务是否在线。
- `/version`: 查看当前版本和进程启动时间。
- `/status`: 查看已索引频道数量与最近一次索引时间。
- `/add <频道链接>`: 动态添加频道，写入数据库并在 `channels.yaml` 末尾追加配置。
- `/remove <频道链接>`: 动态移除频道，仅删除数据库记录，不修改 `channels.yaml`。

机器人启动后会自动注册命令菜单（Telegram 输入框左侧菜单），
可直接点选命令，无需手动完整输入。

当索引过程中出现频道不可访问（删除、封禁、权限异常等）时，
系统会立即向管理员发送告警消息。

系统会在服务器本地时间每天 `00:00` 自动向管理员发送日报，内容包括：

- 当日索引新增数量
- 消息发送失败率

## Deployment Notes

- 不再推荐使用 nohup 方式常驻执行，统一改为 systemd 托管。
- systemd 通过环境文件传参，避免把敏感配置直接写进服务文件。
- 包名为 tg_junction，建议通过 Poetry 管理依赖与构建流程。
- `--session-path` 支持目录或文件路径：
  传目录会自动落到 `default_session`，传文件路径会按该路径使用。
- 相对路径按“当前工作目录”解析，并转换为绝对路径，避免被模块目录影响。
- 当使用 session 路径时，程序会自动创建父目录，便于打包部署场景。
- 当日志路径包含 `YYYYMMDD` 时，长时间运行的进程会在跨天后自动切换到当天日志文件。

## Contributing

Any contributions made are **greatly appreciated**.

If you have a suggestion that would make this better, please fork the repo and create a pull request. You can also simply open an issue with the tag "enhancement".
Don't forget to give the project a star! Thanks again!

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'feat(module):add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

Top contributors:

<a href="https://github.com/bgzo-sandbox/telegram-junction-bot/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=bgzo-sandbox/telegram-junction-bot" alt="contrib.rocks image" />
</a>

## License

All code is licensed under the AGPL-3.0 license. See `LICENSE` for more information.
