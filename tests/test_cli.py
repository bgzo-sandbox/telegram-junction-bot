"""CLI 基础测试。"""

from __future__ import annotations

import logging
import os
import sys
import tempfile
import unittest
from datetime import datetime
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


if __name__ == "__main__":
    unittest.main()