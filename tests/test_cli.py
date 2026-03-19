"""CLI 基础测试。"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

from click.testing import CliRunner

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

import telegram_index
import tg_junction.cli as junction_cli


class CliTests(unittest.TestCase):
    """验证 click CLI 的关键行为。"""

    def setUp(self) -> None:
        self.runner = CliRunner()

    def _create_required_config_files(self) -> tuple[tempfile.TemporaryDirectory, str, str]:
        """创建测试用 channels/secret 配置文件。"""
        temp_dir = tempfile.TemporaryDirectory()
        root = Path(temp_dir.name)

        channels_path = root / "channels.yaml"
        channels_path.write_text("channels:\n  - channel_a\n", encoding="utf-8")

        secret_path = root / "secret.yaml"
        secret_path.write_text(
            "API_ID: '1'\n"
            "API_HASH: hash\n"
            "BOT_TOKEN: token\n"
            "TARGET_USER: user\n",
            encoding="utf-8",
        )
        return temp_dir, str(channels_path), str(secret_path)

    def test_help_outputs_options(self) -> None:
        """帮助信息应展示关键参数。"""
        result = self.runner.invoke(telegram_index.cli, ["--help"])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("--db-path", result.output)
        self.assertIn("--refresh", result.output)

    def test_version_output(self) -> None:
        """版本命令应输出当前版本。"""
        result = self.runner.invoke(junction_cli.cli, ["--version"])

        self.assertEqual(result.exit_code, 0)
        self.assertIn(junction_cli.APP_VERSION, result.output)

    @mock.patch.object(junction_cli, "run_cli")
    def test_required_config_options_are_forwarded(
        self,
        run_cli: mock.Mock,
    ) -> None:
        """必填配置参数应透传到运行时配置。"""
        temp_dir, channels_path, secret_path = self._create_required_config_files()
        self.addCleanup(temp_dir.cleanup)

        result = self.runner.invoke(
            junction_cli.cli,
            [
                "--channels-config",
                channels_path,
                "--secret-config",
                secret_path,
            ],
        )

        self.assertEqual(result.exit_code, 0)
        options = run_cli.call_args.args[0]
        self.assertEqual(options.channels_config_path, Path(channels_path))
        self.assertEqual(options.secret_config_path, Path(secret_path))
        self.assertEqual(options.db_path, Path("data.db"))
        self.assertEqual(options.session_name, "default_session")
        self.assertFalse(options.session_path_mode)
        self.assertEqual(options.refresh_interval, 60)
        self.assertEqual(options.log_path, "./logs/YYYYMMDD.log")
        self.assertFalse(options.refresh)
        self.assertFalse(options.no_refresh)

    def test_missing_required_config_options_fails(self) -> None:
        """未传入必填配置参数时应失败。"""
        result = self.runner.invoke(junction_cli.cli, [])

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("--channels-config", result.output)

        temp_dir, channels_path, _ = self._create_required_config_files()
        self.addCleanup(temp_dir.cleanup)
        result = self.runner.invoke(
            junction_cli.cli,
            ["--channels-config", channels_path],
        )

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("--secret-config", result.output)

    @mock.patch.object(junction_cli, "run_cli")
    def test_custom_options_are_forwarded(self, run_cli: mock.Mock) -> None:
        """自定义参数应覆盖默认值。"""
        temp_dir, channels_path, secret_path = self._create_required_config_files()
        self.addCleanup(temp_dir.cleanup)

        args = [
            "--channels-config",
            channels_path,
            "--secret-config",
            secret_path,
            "--db-path",
            "./runtime/custom.db",
            "--session-name",
            "prod_session",
            "--refresh-interval",
            "15",
            "--log-path",
            "./runtime/YYYYMMDD.log",
            "--refresh",
        ]
        result = self.runner.invoke(junction_cli.cli, args)

        self.assertEqual(result.exit_code, 0)
        options = run_cli.call_args.args[0]
        self.assertEqual(options.channels_config_path, Path(channels_path))
        self.assertEqual(options.secret_config_path, Path(secret_path))
        self.assertEqual(options.db_path, Path("runtime/custom.db"))
        self.assertEqual(options.session_name, "prod_session")
        self.assertFalse(options.session_path_mode)
        self.assertEqual(options.refresh_interval, 15)
        self.assertEqual(options.log_path, "./runtime/YYYYMMDD.log")
        self.assertTrue(options.refresh)

    @mock.patch.object(junction_cli, "run_cli")
    def test_session_path_alias_is_forwarded(self, run_cli: mock.Mock) -> None:
        """session-path 别名应透传到 session_name 字段。"""
        temp_dir, channels_path, secret_path = self._create_required_config_files()
        self.addCleanup(temp_dir.cleanup)
        session_path = str(Path(temp_dir.name) / "sessions" / "prod_session")

        result = self.runner.invoke(
            junction_cli.cli,
            [
                "--channels-config",
                channels_path,
                "--secret-config",
                secret_path,
                "--session-path",
                session_path,
            ],
        )

        self.assertEqual(result.exit_code, 0)
        options = run_cli.call_args.args[0]
        self.assertEqual(options.session_name, session_path)
        self.assertTrue(options.session_path_mode)

    def test_refresh_flags_conflict(self) -> None:
        """refresh 与 no-refresh 不能同时使用。"""
        temp_dir, channels_path, secret_path = self._create_required_config_files()
        self.addCleanup(temp_dir.cleanup)

        result = self.runner.invoke(
            junction_cli.cli,
            [
                "--channels-config",
                channels_path,
                "--secret-config",
                secret_path,
                "--refresh",
                "--no-refresh",
            ],
        )

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("不能同时使用", result.output)

    def test_log_path_date_placeholder(self) -> None:
        """日志路径中的日期占位符应被正确展开。"""
        result = junction_cli.resolve_log_path(
            "./logs/YYYYMMDD.log",
            datetime(2026, 3, 17, 8, 30, 0),
        )

        self.assertEqual(result, Path("logs/20260317.log"))


class LoggingTests(unittest.TestCase):
    """验证日志文件会按日期动态切换。"""

    def test_daily_path_file_handler_switches_file_by_date(self) -> None:
        """跨天写日志时应自动切换到新文件。"""
        current_time = datetime(2026, 3, 17, 23, 59, 0)

        def now_provider() -> datetime:
            return current_time

        with tempfile.TemporaryDirectory() as temp_dir:
            handler = junction_cli.DailyPathFileHandler(
                str(Path(temp_dir) / "YYYYMMDD.log"),
                now_provider=now_provider,
            )
            handler.setFormatter(logging.Formatter("%(message)s"))

            logger = logging.getLogger("test.daily.log.handler")
            logger.handlers = []
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
            logger.propagate = False

            logger.info("day-one")
            current_time = datetime(2026, 3, 18, 0, 1, 0)
            logger.info("day-two")

            handler.close()
            logger.handlers = []

            first_log = Path(temp_dir) / "20260317.log"
            second_log = Path(temp_dir) / "20260318.log"
            self.assertTrue(first_log.exists())
            self.assertTrue(second_log.exists())
            self.assertIn("day-one", first_log.read_text(encoding="utf-8"))
            self.assertIn("day-two", second_log.read_text(encoding="utf-8"))


class FetchLatestIdsTests(unittest.IsolatedAsyncioTestCase):
    """验证刷新数据库与消息发送的边界行为。"""

    async def test_refresh_mode_only_updates_database(self) -> None:
        """refresh 模式下只更新数据库，不发送消息。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_factory = telegram_index.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            junction_cli.upsert_channel(session_factory, "channel_a", 1)
            config_file = junction_cli.config.Config([], "", "", "", "")
            config_file.channels = ["channel_a"]
            junction_cli.config.config_user = "@target_user"

            with mock.patch.object(
                junction_cli.client.channel_monitor,
                "get_channel_latest_id",
                new=mock.AsyncMock(return_value=3),
            ), mock.patch.object(
                junction_cli.client.bot,
                "send_message_to_user",
                new=mock.AsyncMock(),
            ) as send_message:
                await junction_cli.fetch_and_store_latest_ids(
                    config_file,
                    session_factory,
                    "session_a",
                    send_notifications=False,
                )

            channel = junction_cli.get_channel_by_name(session_factory, "channel_a")
            self.assertIsNotNone(channel)
            self.assertEqual(channel.message_id, 3)
            send_message.assert_not_awaited()

    async def test_missing_target_user_skips_notification(self) -> None:
        """未配置 target user 时不应发送消息。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            junction_cli.upsert_channel(session_factory, "channel_b", 2)
            config_file = junction_cli.config.Config([], "", "", "", "")
            config_file.channels = ["channel_b"]
            junction_cli.config.config_user = ""

            with mock.patch.object(
                junction_cli.client.channel_monitor,
                "get_channel_latest_id",
                new=mock.AsyncMock(return_value=4),
            ), mock.patch.object(
                junction_cli.client.bot,
                "send_message_to_user",
                new=mock.AsyncMock(),
            ) as send_message:
                await junction_cli.fetch_and_store_latest_ids(
                    config_file,
                    session_factory,
                    "session_b",
                    send_notifications=True,
                )

            channel = junction_cli.get_channel_by_name(session_factory, "channel_b")
            self.assertIsNotNone(channel)
            self.assertEqual(channel.message_id, 4)
            send_message.assert_not_awaited()

    async def test_fetch_failure_triggers_admin_alert(self) -> None:
        """抓取失败时应触发管理员告警。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            config_file = junction_cli.config.Config([], "", "", "", "")
            config_file.channels = ["channel_c"]

            with mock.patch.object(
                junction_cli.client.channel_monitor,
                "get_channel_latest_id",
                new=mock.AsyncMock(side_effect=RuntimeError("boom")),
            ), mock.patch.object(
                junction_cli.client.bot,
                "broadcast_to_admins",
                new=mock.AsyncMock(return_value=[]),
            ) as broadcast:
                await junction_cli.fetch_and_store_latest_ids(
                    config_file,
                    session_factory,
                    "session_c",
                    send_notifications=True,
                )

            broadcast.assert_awaited_once()
            payload = broadcast.await_args.args[0]
            self.assertIn("索引告警：频道失效", payload)
            self.assertIn("频道 ID: channel_c", payload)

    async def test_fetch_updates_daily_metrics(self) -> None:
        """有新增消息时应累计新增数与发送尝试。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            junction_cli.upsert_channel(session_factory, "channel_d", 1)
            config_file = junction_cli.config.Config([], "", "", "", "")
            config_file.channels = ["channel_d"]
            junction_cli.config.config_user = "@target_user"
            metrics = junction_cli.DailyMetrics(day=date(2026, 3, 18))

            with mock.patch.object(
                junction_cli.client.channel_monitor,
                "get_channel_latest_id",
                new=mock.AsyncMock(return_value=3),
            ), mock.patch.object(
                junction_cli.client.bot,
                "send_message_to_user",
                new=mock.AsyncMock(),
            ):
                await junction_cli.fetch_and_store_latest_ids(
                    config_file,
                    session_factory,
                    "session_d",
                    send_notifications=True,
                    daily_metrics=metrics,
                )

            self.assertEqual(metrics.indexed_new_count, 2)
            self.assertEqual(metrics.send_attempt_count, 2)
            self.assertEqual(metrics.send_fail_count, 0)


class StatusSummaryTests(unittest.TestCase):
    """验证 /status 状态摘要内容。"""

    def test_status_summary_with_empty_database(self) -> None:
        """空库时应显示未索引。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )

            summary = junction_cli.get_status_summary(session_factory)

            self.assertIn("已索引频道数量: 0", summary)
            self.assertIn("最近一次索引时间: 未索引", summary)

    def test_status_summary_with_indexed_channels(self) -> None:
        """有索引记录时应返回频道数与最近时间。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            junction_cli.upsert_channel(session_factory, "channel_a", 1)
            junction_cli.upsert_channel(session_factory, "channel_b", 2)

            summary = junction_cli.get_status_summary(session_factory)

            self.assertIn("已索引频道数量: 2", summary)
            self.assertNotIn("最近一次索引时间: 未索引", summary)


class DailyReportTests(unittest.IsolatedAsyncioTestCase):
    """验证日报统计与跨日行为。"""

    def test_seconds_until_next_midnight(self) -> None:
        """应正确计算到下一个 00:00 的秒数。"""
        seconds = junction_cli.seconds_until_next_midnight(
            datetime(2026, 3, 18, 23, 59, 30)
        )

        self.assertEqual(seconds, 30)

    def test_build_daily_report_message(self) -> None:
        """日报消息应包含新增数量与失败率。"""
        message = junction_cli.build_daily_report_message(
            report_day=date(2026, 3, 18),
            indexed_new_count=12,
            send_attempt_count=10,
            send_fail_count=2,
        )

        self.assertIn("日报 (2026-03-18)", message)
        self.assertIn("当日索引新增数量: 12", message)
        self.assertIn("消息发送失败率: 20.00%", message)

    async def test_emit_daily_report_rollover_once(self) -> None:
        """跨日触发日报时应发送一次并重置统计。"""
        metrics = junction_cli.DailyMetrics(
            day=date(2026, 3, 17),
            indexed_new_count=8,
            send_attempt_count=4,
            send_fail_count=1,
        )

        with mock.patch.object(
            junction_cli.client.bot,
            "broadcast_to_admins",
            new=mock.AsyncMock(return_value=[]),
        ) as broadcast:
            await junction_cli.emit_daily_report(
                metrics,
                datetime(2026, 3, 18, 0, 0, 0),
            )

        broadcast.assert_awaited_once()
        payload = broadcast.await_args.args[0]
        self.assertIn("日报 (2026-03-17)", payload)
        self.assertEqual(metrics.day, date(2026, 3, 18))
        self.assertEqual(metrics.indexed_new_count, 0)
        self.assertEqual(metrics.send_attempt_count, 0)
        self.assertEqual(metrics.send_fail_count, 0)


class ChannelAdminCommandTests(unittest.IsolatedAsyncioTestCase):
    """验证 /add 与 /remove 相关核心逻辑。"""

    def test_parse_channel_name_supports_link_and_username(self) -> None:
        """应支持 t.me 链接和 @username 输入。"""
        self.assertEqual(
            junction_cli.parse_channel_name("https://t.me/example_channel"),
            "example_channel",
        )
        self.assertEqual(
            junction_cli.parse_channel_name("@example_channel"),
            "example_channel",
        )
        self.assertEqual(
            junction_cli.parse_channel_name("t.me/example_channel?single"),
            "example_channel",
        )

    def test_append_channel_to_yaml_only_appends_tail(self) -> None:
        """追加频道时应保留原内容，仅在末尾新增一行。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            channels_path = Path(temp_dir) / "channels.yaml"
            original = "channels:\n  - old_channel # old\n"
            channels_path.write_text(original, encoding="utf-8")

            junction_cli.append_channel_to_yaml(
                channels_path,
                "new_channel",
                "New Channel",
            )

            updated = channels_path.read_text(encoding="utf-8")
            self.assertTrue(updated.startswith(original))
            self.assertIn("  - new_channel # New Channel\n", updated)

    async def test_add_channel_command_inserts_db_and_appends_config(self) -> None:
        """add 命令应写库并在配置末尾追加。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            channels_path = Path(temp_dir) / "channels.yaml"
            channels_path.write_text("channels:\n  - old_channel # old\n", encoding="utf-8")
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )

            with mock.patch.object(
                junction_cli.client.channel_monitor,
                "get_channel_metadata",
                new=mock.AsyncMock(return_value=("My Channel", 100)),
            ):
                result = await junction_cli.add_channel_command(
                    "https://t.me/new_channel",
                    channels_config_path=channels_path,
                    session_factory=session_factory,
                    session_name="session_x",
                )

            self.assertIn("添加成功", result)
            self.assertIsNotNone(
                junction_cli.get_channel_by_name(session_factory, "new_channel")
            )
            content = channels_path.read_text(encoding="utf-8")
            self.assertIn("  - new_channel # My Channel\n", content)

    async def test_add_channel_command_duplicate_skips_append(self) -> None:
        """重复添加同一频道时应返回已存在且不重复追加。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            channels_path = Path(temp_dir) / "channels.yaml"
            channels_path.write_text("channels:\n  - old_channel # old\n", encoding="utf-8")
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            junction_cli.upsert_channel(session_factory, "old_channel", 10)

            with mock.patch.object(
                junction_cli.client.channel_monitor,
                "get_channel_metadata",
                new=mock.AsyncMock(),
            ) as metadata:
                result = await junction_cli.add_channel_command(
                    "old_channel",
                    channels_config_path=channels_path,
                    session_factory=session_factory,
                    session_name="session_x",
                )

            self.assertIn("已存在", result)
            metadata.assert_not_awaited()
            content = channels_path.read_text(encoding="utf-8")
            self.assertEqual(content.count("old_channel"), 1)

    async def test_remove_channel_command_only_updates_database(self) -> None:
        """remove 命令应只删库，不修改 channels.yaml。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            channels_path = Path(temp_dir) / "channels.yaml"
            original = "channels:\n  - old_channel # old\n"
            channels_path.write_text(original, encoding="utf-8")
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            junction_cli.upsert_channel(session_factory, "old_channel", 10)

            result = await junction_cli.remove_channel_command(
                "https://t.me/old_channel",
                session_factory=session_factory,
            )

            self.assertIn("移除成功", result)
            self.assertIsNone(
                junction_cli.get_channel_by_name(session_factory, "old_channel")
            )
            self.assertEqual(channels_path.read_text(encoding="utf-8"), original)


class IntegrationFlowTests(unittest.IsolatedAsyncioTestCase):
    """验证核心流程链路回归。"""

    async def test_add_index_status_flow(self) -> None:
        """应支持从添加频道到索引更新再到状态查询。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            channels_path = Path(temp_dir) / "channels.yaml"
            channels_path.write_text("channels:\n", encoding="utf-8")
            session_factory = junction_cli.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )

            with mock.patch.object(
                junction_cli.client.channel_monitor,
                "get_channel_metadata",
                new=mock.AsyncMock(return_value=("Flow Channel", 1)),
            ):
                add_result = await junction_cli.add_channel_command(
                    "https://t.me/flow_channel",
                    channels_config_path=channels_path,
                    session_factory=session_factory,
                    session_name="session_flow",
                )

            self.assertIn("添加成功", add_result)

            config_file = junction_cli.config.Config([], "", "", "", "")
            config_file.channels = ["flow_channel"]
            junction_cli.config.config_user = "@target_user"

            with mock.patch.object(
                junction_cli.client.channel_monitor,
                "get_channel_latest_id",
                new=mock.AsyncMock(return_value=3),
            ), mock.patch.object(
                junction_cli.client.bot,
                "send_message_to_user",
                new=mock.AsyncMock(),
            ):
                await junction_cli.fetch_and_store_latest_ids(
                    config_file,
                    session_factory,
                    "session_flow",
                    send_notifications=True,
                )

            summary = junction_cli.get_status_summary(session_factory)
            self.assertIn("已索引频道数量: 1", summary)
            self.assertNotIn("最近一次索引时间: 未索引", summary)


class SessionPathTests(unittest.TestCase):
    """验证 session 路径处理行为。"""

    def test_normalize_session_name_creates_parent_directory(self) -> None:
        """自定义 session 路径时应自动创建父目录。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_file = Path(temp_dir) / "sessions" / "service_session"
            result = junction_cli.normalize_session_name(str(session_file))

            self.assertEqual(result, str(session_file.resolve()))
            self.assertTrue(session_file.parent.exists())

    def test_normalize_session_name_accepts_directory(self) -> None:
        """目录形式的 session-path 应自动补默认会话名。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_dir = Path(temp_dir) / "sessions"
            session_dir.mkdir(parents=True, exist_ok=True)

            result = junction_cli.normalize_session_name(str(session_dir))

            self.assertEqual(
                result,
                str((session_dir / "default_session").resolve()),
            )

    def test_normalize_session_name_force_path_mode(self) -> None:
        """force_path=True 时应将无斜杠输入也按路径处理。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            original_cwd = Path.cwd()
            try:
                os.chdir(temp_dir)
                result = junction_cli.normalize_session_name("config", force_path=True)
                self.assertEqual(
                    result,
                    str((Path(temp_dir) / "config" / "default_session").resolve()),
                )
                self.assertTrue((Path(temp_dir) / "config").exists())
            finally:
                os.chdir(original_cwd)


class ConfigLoadingTests(unittest.TestCase):
    """验证 secret 配置中的管理员列表解析逻辑。"""

    def _write_config_files(
        self,
        secret_content: str,
    ) -> tuple[tempfile.TemporaryDirectory, Path, Path]:
        temp_dir = tempfile.TemporaryDirectory()
        root = Path(temp_dir.name)

        channels_path = root / "channels.yaml"
        channels_path.write_text("channels:\n  - channel_a\n", encoding="utf-8")

        secret_path = root / "secret.yaml"
        secret_path.write_text(secret_content, encoding="utf-8")
        return temp_dir, channels_path, secret_path

    def test_load_config_parses_target_admin_list(self) -> None:
        """管理员列表应被标准化并去重。"""
        temp_dir, channels_path, secret_path = self._write_config_files(
            "API_ID: '1'\n"
            "API_HASH: hash\n"
            "BOT_TOKEN: token\n"
            "TARGET_USER: user\n"
            "TARGET_ADMIN_LIST:\n"
            "  - 123\n"
            "  - '456'\n"
            "  - 123\n"
        )
        self.addCleanup(temp_dir.cleanup)

        loaded = junction_cli.load_config(channels_path, secret_path)

        self.assertEqual(loaded.target_admin_list, [123, 456])

    def test_load_config_allows_missing_target_admin_list(self) -> None:
        """未配置管理员列表时应回退为空列表。"""
        temp_dir, channels_path, secret_path = self._write_config_files(
            "API_ID: '1'\n"
            "API_HASH: hash\n"
            "BOT_TOKEN: token\n"
            "TARGET_USER: user\n"
        )
        self.addCleanup(temp_dir.cleanup)

        loaded = junction_cli.load_config(channels_path, secret_path)

        self.assertEqual(loaded.target_admin_list, [])

    def test_load_config_rejects_invalid_target_admin_item(self) -> None:
        """管理员列表包含非法项时应报错。"""
        temp_dir, channels_path, secret_path = self._write_config_files(
            "API_ID: '1'\n"
            "API_HASH: hash\n"
            "BOT_TOKEN: token\n"
            "TARGET_USER: user\n"
            "TARGET_ADMIN_LIST:\n"
            "  - 123\n"
            "  - bad_user\n"
        )
        self.addCleanup(temp_dir.cleanup)

        with self.assertRaisesRegex(ValueError, "不是合法整数"):
            junction_cli.load_config(channels_path, secret_path)

    def test_load_config_rejects_non_list_target_admin(self) -> None:
        """管理员配置不是列表时应报错。"""
        temp_dir, channels_path, secret_path = self._write_config_files(
            "API_ID: '1'\n"
            "API_HASH: hash\n"
            "BOT_TOKEN: token\n"
            "TARGET_USER: user\n"
            "TARGET_ADMIN_LIST: 123\n"
        )
        self.addCleanup(temp_dir.cleanup)

        with self.assertRaisesRegex(ValueError, "必须是列表"):
            junction_cli.load_config(channels_path, secret_path)

    def test_cli_shows_clear_error_for_invalid_target_admin(self) -> None:
        """CLI 启动时应输出管理员配置错误信息。"""
        temp_dir, channels_path, secret_path = self._write_config_files(
            "API_ID: '1'\n"
            "API_HASH: hash\n"
            "BOT_TOKEN: token\n"
            "TARGET_USER: user\n"
            "TARGET_ADMIN_LIST: invalid\n"
        )
        self.addCleanup(temp_dir.cleanup)

        runner = CliRunner()
        result = runner.invoke(
            junction_cli.cli,
            [
                "--channels-config",
                str(channels_path),
                "--secret-config",
                str(secret_path),
            ],
        )

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("TARGET_ADMIN_LIST 必须是列表", result.output)


if __name__ == "__main__":
    unittest.main()