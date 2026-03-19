#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Telegram 频道通知程序 CLI 入口。
@Author : bGZo
@Date : 2025-08-12
@Links : https://github.com/bGZo
"""
import asyncio
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, List, Optional

import click
import yaml
from sqlalchemy import Column, DateTime, Integer, String, create_engine, func, text
from sqlalchemy.orm import declarative_base, sessionmaker

import client.bot
import client.channel_monitor
import config.config as config

APP_VERSION = "0.1.0"
LOGGER = logging.getLogger(__name__)
BASE_DIR = Path(__file__).resolve().parent
Base = declarative_base()


class Channel(Base):
    """记录频道最新消息 ID。"""

    __tablename__ = "channel_lastest_id"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    message_id = Column(Integer)
    updated_at = Column(DateTime, nullable=True)


@dataclass(slots=True)
class RuntimeOptions:
    """运行时 CLI 参数。"""

    channels_config_path: Path
    secret_config_path: Path
    db_path: Path
    session_name: str
    session_path_mode: bool
    refresh_interval: int
    log_path: str
    refresh: bool
    no_refresh: bool


@dataclass(slots=True)
class DailyMetrics:
    """按自然日累计索引与发送统计。"""

    day: date
    indexed_new_count: int = 0
    send_attempt_count: int = 0
    send_fail_count: int = 0

    def record_index_delta(self, delta: int) -> None:
        """记录当次新增索引数量。"""
        if delta > 0:
            self.indexed_new_count += delta

    def record_send_attempt(self, failed: bool) -> None:
        """记录消息发送尝试与失败数量。"""
        self.send_attempt_count += 1
        if failed:
            self.send_fail_count += 1

    def rollover(self, next_day: date) -> tuple[date, int, int, int]:
        """返回上一日快照并重置统计。"""
        snapshot = (
            self.day,
            self.indexed_new_count,
            self.send_attempt_count,
            self.send_fail_count,
        )
        self.day = next_day
        self.indexed_new_count = 0
        self.send_attempt_count = 0
        self.send_fail_count = 0
        return snapshot


def resolve_log_path(
    log_path_pattern: str,
    current_time: Optional[datetime] = None,
) -> Path:
    """将日志路径中的日期占位符展开成当天日期。"""
    timestamp = current_time or datetime.now()
    resolved = log_path_pattern.replace("YYYYMMDD", timestamp.strftime("%Y%m%d"))
    return Path(resolved)


class DailyPathFileHandler(logging.Handler):
    """根据当前日期动态切换目标日志文件。"""

    def __init__(
        self,
        log_path_pattern: str,
        now_provider: Optional[Callable[[], datetime]] = None,
    ) -> None:
        super().__init__()
        self.log_path_pattern = log_path_pattern
        self.now_provider = now_provider or datetime.now
        self._current_log_path: Optional[Path] = None
        self._file_handler: Optional[logging.FileHandler] = None

    @property
    def current_log_path(self) -> Optional[Path]:
        """返回当前正在写入的日志文件路径。"""
        return self._current_log_path

    def _build_file_handler(self, log_path: Path) -> logging.FileHandler:
        """为目标日期文件创建底层 FileHandler。"""
        log_path.parent.mkdir(parents=True, exist_ok=True)
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setLevel(self.level)
        if self.formatter is not None:
            file_handler.setFormatter(self.formatter)
        return file_handler

    def _refresh_handler(self) -> None:
        """如日期变化则切换到底层文件处理器。"""
        next_log_path = resolve_log_path(
            self.log_path_pattern,
            current_time=self.now_provider(),
        )
        if next_log_path == self._current_log_path and self._file_handler is not None:
            return

        previous_handler = self._file_handler
        self._file_handler = self._build_file_handler(next_log_path)
        self._current_log_path = next_log_path
        if previous_handler is not None:
            previous_handler.close()

    def setFormatter(self, fmt: logging.Formatter) -> None:
        """同步更新当前底层 handler 的 formatter。"""
        super().setFormatter(fmt)
        if self._file_handler is not None:
            self._file_handler.setFormatter(fmt)

    def emit(self, record: logging.LogRecord) -> None:
        """写日志前检查是否需要切换到当天文件。"""
        self.acquire()
        try:
            self._refresh_handler()
            if self._file_handler is not None:
                self._file_handler.emit(record)
        finally:
            self.release()

    def close(self) -> None:
        """关闭底层文件句柄。"""
        try:
            if self._file_handler is not None:
                self._file_handler.close()
                self._file_handler = None
        finally:
            super().close()


def setup_logging(log_path_pattern: str) -> Path:
    """初始化文件日志并返回最终日志路径。"""
    file_handler = DailyPathFileHandler(log_path_pattern)
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    )
    logging.basicConfig(
        level=logging.INFO,
        handlers=[file_handler],
        force=True,
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    log_path = resolve_log_path(log_path_pattern)
    LOGGER.info("日志初始化完成: %s", log_path)
    return log_path


def create_session_factory(db_path: Path) -> sessionmaker:
    """根据数据库路径创建 SQLAlchemy 会话工厂。"""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{db_path.resolve()}", echo=False)
    Base.metadata.create_all(engine)
    with engine.connect() as connection:
        columns = connection.execute(text("PRAGMA table_info(channel_lastest_id)"))
        column_names = {row[1] for row in columns}
        if "updated_at" not in column_names:
            connection.execute(
                text("ALTER TABLE channel_lastest_id ADD COLUMN updated_at DATETIME")
            )
            connection.commit()
    return sessionmaker(bind=engine)


def normalize_session_name(session_name: str, force_path: bool = False) -> str:
    """标准化 session 名称/路径，并在路径模式下创建父目录。"""
    raw_value = session_name.strip()
    if not raw_value:
        return "default_session"

    session_path = Path(raw_value).expanduser()
    treat_as_path = force_path or (
        session_path.is_absolute()
        or session_path.parent != Path(".")
        or session_path.exists()
    )
    if not treat_as_path:
        return raw_value

    # 允许将目录作为 --session-path 传入，自动补默认会话名。
    if session_path.exists() and session_path.is_dir():
        session_path = session_path / "default_session"
    elif raw_value.endswith("/") or raw_value.endswith("\\"):
        session_path = session_path / "default_session"
    elif force_path and session_path.parent == Path(".") and session_path.suffix == "":
        session_path = session_path / "default_session"

    session_path.parent.mkdir(parents=True, exist_ok=True)
    return str(session_path.resolve())


def load_config(channels_config_path: Path, secret_config_path: Path) -> config.Config:
    """从 YAML 文件中加载 Telegram 配置。"""
    with channels_config_path.open("r", encoding="utf-8") as channels_file:
        channel_data = yaml.safe_load(channels_file) or {}

    with secret_config_path.open("r", encoding="utf-8") as secret_file:
        secret_data = yaml.safe_load(secret_file) or {}

    target_admin_list = parse_target_admin_list(
        secret_data.get("TARGET_ADMIN_LIST"),
    )

    return config.Config(
        channel_data.get("channels", []),
        secret_data.get("API_ID", ""),
        secret_data.get("API_HASH", ""),
        secret_data.get("BOT_TOKEN", ""),
        secret_data.get("TARGET_USER", ""),
        target_admin_list,
    )


def parse_target_admin_list(raw_value: Any) -> List[int]:
    """解析并校验管理员用户 ID 列表。"""
    if raw_value is None:
        return []
    if not isinstance(raw_value, list):
        raise ValueError("TARGET_ADMIN_LIST 必须是列表")

    normalized: List[int] = []
    seen = set()
    for index, item in enumerate(raw_value):
        if isinstance(item, bool):
            raise ValueError(
                f"TARGET_ADMIN_LIST 第 {index + 1} 项类型非法: bool"
            )
        if isinstance(item, int):
            user_id = item
        elif isinstance(item, str):
            stripped = item.strip()
            if not stripped.isdigit():
                raise ValueError(
                    f"TARGET_ADMIN_LIST 第 {index + 1} 项不是合法整数: {item}"
                )
            user_id = int(stripped)
        else:
            raise ValueError(
                f"TARGET_ADMIN_LIST 第 {index + 1} 项类型非法: "
                f"{type(item).__name__}"
            )

        if user_id in seen:
            continue
        seen.add(user_id)
        normalized.append(user_id)
    return normalized


def init_config(target: config.Config) -> None:
    """将读取到的配置注入共享模块。"""
    config.API_ID = target.api_id
    config.API_HASH = target.api_hash
    config.BOT_TOKEN = target.bot_token
    config.config_user = target.target_user
    config.config_admin_list = target.target_admin_list


def get_channel_by_name(session_factory: sessionmaker, name: str) -> Optional[Channel]:
    """按频道名称查询数据库记录。"""
    with session_factory() as session:
        return session.query(Channel).filter(Channel.name == name).first()


def parse_channel_name(raw_input: str) -> str:
    """将频道链接/用户名标准化为频道名。"""
    candidate = raw_input.strip()
    if not candidate:
        raise ValueError("频道链接不能为空")

    candidate = re.sub(r"^https?://", "", candidate, flags=re.IGNORECASE)
    if candidate.startswith("t.me/"):
        candidate = candidate[len("t.me/"):]
    if candidate.startswith("@"):
        candidate = candidate[1:]
    candidate = candidate.split("?", 1)[0].split("/", 1)[0].strip()

    if not candidate:
        raise ValueError("无法解析频道链接，请使用 /add <频道链接>")
    return candidate


def upsert_channel(
    session_factory: sessionmaker,
    channel_name: str,
    message_id: Optional[int],
) -> None:
    """创建或更新频道记录。"""
    with session_factory() as session:
        channel = session.query(Channel).filter(Channel.name == channel_name).first()
        if channel is None:
            channel = Channel(
                name=channel_name,
                message_id=message_id,
                updated_at=datetime.now(),
            )
            session.add(channel)
        else:
            channel.message_id = message_id
            channel.updated_at = datetime.now()
        session.commit()


def remove_channel(session_factory: sessionmaker, channel_name: str) -> bool:
    """从数据库移除频道，返回是否删除成功。"""
    with session_factory() as session:
        channel = session.query(Channel).filter(Channel.name == channel_name).first()
        if channel is None:
            return False
        session.delete(channel)
        session.commit()
        return True


def append_channel_to_yaml(
    channels_config_path: Path,
    channel_id: str,
    channel_title: str,
) -> None:
    """在 channels.yaml 末尾追加频道，不重写原文件。"""
    append_line = f"  - {channel_id} # {channel_title}\n"
    with channels_config_path.open("a+", encoding="utf-8") as config_file:
        config_file.seek(0)
        content = config_file.read()
        if f"- {channel_id}" in content:
            return
        if content and not content.endswith("\n"):
            config_file.write("\n")
        config_file.write(append_line)


async def add_channel_command(
    raw_channel_input: str,
    *,
    channels_config_path: Path,
    session_factory: sessionmaker,
    session_name: str,
) -> str:
    """添加频道到数据库并追加到配置文件。"""
    channel_name = parse_channel_name(raw_channel_input)

    if get_channel_by_name(session_factory, channel_name) is not None:
        return f"添加跳过：频道 {channel_name} 已存在"

    channel_title, latest_id = await client.channel_monitor.get_channel_metadata(
        channel_name,
        session_name=session_name,
    )
    if latest_id is None:
        return f"添加失败：无法读取频道 {channel_name} 的最新消息"

    upsert_channel(session_factory, channel_name, latest_id)
    append_channel_to_yaml(channels_config_path, channel_name, channel_title)
    return (
        f"添加成功\n"
        f"频道 ID: {channel_name}\n"
        f"频道名称: {channel_title}\n"
        f"最新消息 ID: {latest_id}"
    )


async def remove_channel_command(
    raw_channel_input: str,
    *,
    session_factory: sessionmaker,
) -> str:
    """从数据库移除频道，不修改配置文件。"""
    channel_name = parse_channel_name(raw_channel_input)
    deleted = remove_channel(session_factory, channel_name)
    if not deleted:
        return f"移除失败：频道 {channel_name} 不存在"
    return f"移除成功：频道 {channel_name} 已从数据库删除"


def get_status_summary(session_factory: sessionmaker) -> str:
    """汇总当前索引状态，供 /status 命令使用。"""
    with session_factory() as session:
        channel_count = session.query(func.count(Channel.id)).scalar() or 0
        last_index_time = session.query(func.max(Channel.updated_at)).scalar()

    if last_index_time is None:
        latest_text = "未索引"
    else:
        latest_text = last_index_time.strftime("%Y-%m-%d %H:%M:%S")
    return (
        f"系统状态\n"
        f"已索引频道数量: {channel_count}\n"
        f"最近一次索引时间: {latest_text}"
    )


async def start_bot_commands(runtime: client.bot.CommandRuntime) -> client.bot.Application:
    """启动管理员命令轮询。"""
    application = client.bot.create_command_application(runtime)
    await application.initialize()
    await client.bot.configure_command_menu(application)
    if application.updater is None:
        raise RuntimeError("Telegram updater 未初始化")
    await application.start()
    await application.updater.start_polling()
    LOGGER.info("管理员命令轮询已启动")
    return application


async def stop_bot_commands(application: Optional[client.bot.Application]) -> None:
    """停止管理员命令轮询。"""
    if application is None:
        return
    if application.updater is not None:
        await application.updater.stop()
    await application.stop()
    await application.shutdown()
    LOGGER.info("管理员命令轮询已停止")


def seconds_until_next_midnight(now: datetime) -> int:
    """计算距离下一个本地 00:00 的秒数。"""
    next_midnight = (now + timedelta(days=1)).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    return int((next_midnight - now).total_seconds())


def build_daily_report_message(
    report_day: date,
    indexed_new_count: int,
    send_attempt_count: int,
    send_fail_count: int,
) -> str:
    """构建日报文本。"""
    if send_attempt_count == 0:
        fail_rate = 0.0
    else:
        fail_rate = (send_fail_count / send_attempt_count) * 100
    return (
        f"日报 ({report_day.isoformat()})\n"
        f"当日索引新增数量: {indexed_new_count}\n"
        f"消息发送失败率: {fail_rate:.2f}%"
    )


async def daily_report_loop(daily_metrics: DailyMetrics) -> None:
    """每天本地时间 00:00 推送上一日统计。"""
    while True:
        sleep_seconds = seconds_until_next_midnight(datetime.now())
        await asyncio.sleep(max(1, sleep_seconds))
        await emit_daily_report(daily_metrics, datetime.now())


async def emit_daily_report(daily_metrics: DailyMetrics, now: datetime) -> None:
    """发送上一自然日统计并重置计数器。"""
    next_day = now.date()
    report_day, index_count, send_attempts, send_failures = daily_metrics.rollover(
        next_day
    )
    report_message = build_daily_report_message(
        report_day,
        index_count,
        send_attempts,
        send_failures,
    )
    await client.bot.broadcast_to_admins(report_message)


async def init_database(
    channels: List[str],
    session_factory: sessionmaker,
    session_name: str,
) -> None:
    """为未入库的频道初始化最新消息 ID。"""
    for channel_id in channels:
        if get_channel_by_name(session_factory, channel_id):
            continue

        message_id = await client.channel_monitor.get_channel_latest_id(
            channel_id,
            session_name=session_name,
        )
        upsert_channel(session_factory, channel_id, message_id)
        LOGGER.info("初始化频道 %s 完成", channel_id)


async def fetch_and_store_latest_ids(
    config_file: config.Config,
    session_factory: sessionmaker,
    session_name: str,
    send_notifications: bool = True,
    daily_metrics: Optional[DailyMetrics] = None,
) -> None:
    """拉取频道最新消息并更新数据库。"""
    target_user = (config.config_user or "").strip()

    for channel_id in config_file.channels:
        try:
            latest_id = await client.channel_monitor.get_channel_latest_id(
                channel_id,
                session_name=session_name,
            )
        except Exception as exc:
            LOGGER.exception("获取频道 %s 最新消息 ID 失败", channel_id)
            admin_message = (
                "索引告警：频道失效\n"
                f"频道 ID: {channel_id}\n"
                f"频道名称: {channel_id}\n"
                f"错误信息: {type(exc).__name__}: {exc}"
            )
            await client.bot.broadcast_to_admins(admin_message)
            continue

        if latest_id is None:
            LOGGER.warning("频道 %s 最新消息 ID 为空，跳过", channel_id)
            continue

        channel = get_channel_by_name(session_factory, channel_id)
        if channel is None:
            LOGGER.info("频道 %s 不存在，写入初始记录", channel_id)
            upsert_channel(session_factory, channel_id, latest_id)
            continue

        old_id = channel.message_id
        if old_id == latest_id:
            LOGGER.info("频道 %s 没有新消息", channel_id)
            continue

        if old_id is not None and daily_metrics is not None:
            daily_metrics.record_index_delta(latest_id - old_id)

        LOGGER.info(
            "频道 %s 历史消息 ID=%s，最新消息 ID=%s",
            channel_id,
            old_id,
            latest_id,
        )
        if not send_notifications:
            LOGGER.info("refresh 模式仅刷新数据库，跳过频道 %s 的消息发送", channel_id)
        elif not target_user:
            LOGGER.info("未配置 TARGET_USER，跳过频道 %s 的消息发送", channel_id)
        elif old_id is not None:
            for msg_id in range(old_id + 1, latest_id + 1):
                notification_url = f"http://t.me/{channel_id}/{msg_id}"
                try:
                    await client.bot.send_message_to_user(
                        target_user,
                        notification_url,
                    )
                    if daily_metrics is not None:
                        daily_metrics.record_send_attempt(failed=False)
                except Exception:
                    if daily_metrics is not None:
                        daily_metrics.record_send_attempt(failed=True)
                    LOGGER.exception("发送消息到用户失败: %s", channel_id)
                    continue

        upsert_channel(session_factory, channel_id, latest_id)
        LOGGER.info("频道 %s 已更新到最新消息 ID", channel_id)


async def run_application(options: RuntimeOptions) -> None:
    """根据运行参数启动主流程。"""
    config_file = load_config(
        options.channels_config_path,
        options.secret_config_path,
    )
    init_config(config_file)
    session_factory = create_session_factory(options.db_path)
    started_at = datetime.now()
    daily_metrics = DailyMetrics(day=started_at.date())
    normalized_session_name = normalize_session_name(
        options.session_name,
        force_path=options.session_path_mode,
    )
    command_app: Optional[client.bot.Application] = None
    report_task: Optional[asyncio.Task] = None

    LOGGER.info(
        "启动参数 channels=%s secret=%s db_path=%s session_name=%s refresh_interval=%s log_path=%s refresh=%s no_refresh=%s",
        options.channels_config_path,
        options.secret_config_path,
        options.db_path,
        normalized_session_name,
        options.refresh_interval,
        options.log_path,
        options.refresh,
        options.no_refresh,
    )

    try:
        if not options.no_refresh:
            await init_database(
                config_file.channels,
                session_factory,
                normalized_session_name,
            )

        if options.refresh:
            await fetch_and_store_latest_ids(
                config_file,
                session_factory,
                normalized_session_name,
                send_notifications=False,
            )
            LOGGER.info("refresh 模式执行完成，程序退出")
            return

        runtime = client.bot.CommandRuntime(
            app_version=APP_VERSION,
            started_at=started_at,
            get_status_text=lambda: get_status_summary(session_factory),
            add_channel=lambda raw: add_channel_command(
                raw,
                channels_config_path=options.channels_config_path,
                session_factory=session_factory,
                session_name=normalized_session_name,
            ),
            remove_channel=lambda raw: remove_channel_command(
                raw,
                session_factory=session_factory,
            ),
        )
        command_app = await start_bot_commands(runtime)
        report_task = asyncio.create_task(daily_report_loop(daily_metrics))

        while True:
            try:
                await fetch_and_store_latest_ids(
                    config_file,
                    session_factory,
                    normalized_session_name,
                    send_notifications=True,
                    daily_metrics=daily_metrics,
                )
            except Exception:
                LOGGER.exception("主循环异常")
            await asyncio.sleep(options.refresh_interval * 60)
    finally:
        if report_task is not None:
            report_task.cancel()
            try:
                await report_task
            except asyncio.CancelledError:
                pass
        await stop_bot_commands(command_app)


def run_cli(options: RuntimeOptions) -> None:
    """同步包装器，用于从 click 命令入口启动异步主流程。"""
    log_path = setup_logging(options.log_path)
    LOGGER.info("CLI 入口启动，日志文件=%s", log_path)
    try:
        asyncio.run(run_application(options))
    except ValueError as exc:
        raise click.ClickException(str(exc)) from exc


@click.command(context_settings={"help_option_names": ["--help"]})
@click.option(
    "--channels-config",
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="频道配置文件路径（YAML，必填）。",
)
@click.option(
    "--secret-config",
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="密钥配置文件路径（YAML，必填）。",
)
@click.option(
    "--db-path",
    default=Path("./data.db"),
    show_default=True,
    type=click.Path(dir_okay=False, path_type=Path),
    help="指定数据库文件路径。",
)
@click.option(
    "--session-name",
    default="default_session",
    show_default=True,
    help="指定 Telegram 会话名称。",
)
@click.option(
    "--session-path",
    default=None,
    help="指定 Telegram 会话路径（文件或目录）。",
)
@click.option(
    "--refresh-interval",
    default=60,
    show_default=True,
    type=click.IntRange(min=1),
    help="指定刷新间隔，单位为分钟。",
)
@click.option(
    "--log-path",
    default="./logs/YYYYMMDD.log",
    show_default=True,
    help="指定日志文件路径，支持 YYYYMMDD 日期占位符。",
)
@click.option(
    "--refresh",
    is_flag=True,
    help="执行一次索引刷新并在完成后退出。",
)
@click.option(
    "--no-refresh",
    is_flag=True,
    help="启动时跳过初始化索引。",
)
@click.version_option(APP_VERSION, prog_name="telegram-index")
def cli(
    channels_config: Path,
    secret_config: Path,
    db_path: Path,
    session_name: str,
    session_path: Optional[str],
    refresh_interval: int,
    log_path: str,
    refresh: bool,
    no_refresh: bool,
) -> None:
    """Telegram 频道通知程序命令行入口。"""
    if refresh and no_refresh:
        raise click.UsageError("--refresh 和 --no-refresh 不能同时使用")

    session_value = session_path if session_path else session_name
    session_path_mode = session_path is not None

    options = RuntimeOptions(
        channels_config_path=channels_config,
        secret_config_path=secret_config,
        db_path=db_path,
        session_name=session_value,
        session_path_mode=session_path_mode,
        refresh_interval=refresh_interval,
        log_path=log_path,
        refresh=refresh,
        no_refresh=no_refresh,
    )
    run_cli(options)


if __name__ == "__main__":
    cli()
