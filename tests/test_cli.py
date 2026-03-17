"""CLI 基础测试。"""

from __future__ import annotations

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


class CliTests(unittest.TestCase):
    """验证 click CLI 的关键行为。"""

    def setUp(self) -> None:
        self.runner = CliRunner()

    def test_help_outputs_options(self) -> None:
        """帮助信息应展示关键参数。"""
        result = self.runner.invoke(telegram_index.cli, ["--help"])

        self.assertEqual(result.exit_code, 0)
        self.assertIn("--db-path", result.output)
        self.assertIn("--refresh", result.output)

    def test_version_output(self) -> None:
        """版本命令应输出当前版本。"""
        result = self.runner.invoke(telegram_index.cli, ["--version"])

        self.assertEqual(result.exit_code, 0)
        self.assertIn(telegram_index.APP_VERSION, result.output)

    @mock.patch.object(telegram_index, "run_cli")
    def test_default_options_are_forwarded(self, run_cli: mock.Mock) -> None:
        """默认参数应按预期透传到运行时配置。"""
        result = self.runner.invoke(telegram_index.cli, [])

        self.assertEqual(result.exit_code, 0)
        options = run_cli.call_args.args[0]
        self.assertEqual(options.db_path, Path("data.db"))
        self.assertEqual(options.session_name, "default_session")
        self.assertEqual(options.refresh_interval, 60)
        self.assertEqual(options.log_path, "./logs/YYYYMMDD.log")
        self.assertFalse(options.refresh)
        self.assertFalse(options.no_refresh)

    @mock.patch.object(telegram_index, "run_cli")
    def test_custom_options_are_forwarded(self, run_cli: mock.Mock) -> None:
        """自定义参数应覆盖默认值。"""
        args = [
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
        result = self.runner.invoke(telegram_index.cli, args)

        self.assertEqual(result.exit_code, 0)
        options = run_cli.call_args.args[0]
        self.assertEqual(options.db_path, Path("runtime/custom.db"))
        self.assertEqual(options.session_name, "prod_session")
        self.assertEqual(options.refresh_interval, 15)
        self.assertEqual(options.log_path, "./runtime/YYYYMMDD.log")
        self.assertTrue(options.refresh)

    def test_refresh_flags_conflict(self) -> None:
        """refresh 与 no-refresh 不能同时使用。"""
        result = self.runner.invoke(
            telegram_index.cli,
            ["--refresh", "--no-refresh"],
        )

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("不能同时使用", result.output)

    def test_log_path_date_placeholder(self) -> None:
        """日志路径中的日期占位符应被正确展开。"""
        result = telegram_index.resolve_log_path(
            "./logs/YYYYMMDD.log",
            datetime(2026, 3, 17, 8, 30, 0),
        )

        self.assertEqual(result, Path("logs/20260317.log"))


class FetchLatestIdsTests(unittest.IsolatedAsyncioTestCase):
    """验证刷新数据库与消息发送的边界行为。"""

    async def test_refresh_mode_only_updates_database(self) -> None:
        """refresh 模式下只更新数据库，不发送消息。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_factory = telegram_index.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            telegram_index.upsert_channel(session_factory, "channel_a", 1)
            config_file = telegram_index.config.Config([], "", "", "", "")
            config_file.channels = ["channel_a"]
            telegram_index.config.config_user = "@target_user"

            with mock.patch.object(
                telegram_index.client.channel_monitor,
                "get_channel_latest_id",
                new=mock.AsyncMock(return_value=3),
            ), mock.patch.object(
                telegram_index.client.bot,
                "send_message_to_user",
                new=mock.AsyncMock(),
            ) as send_message:
                await telegram_index.fetch_and_store_latest_ids(
                    config_file,
                    session_factory,
                    "session_a",
                    send_notifications=False,
                )

            channel = telegram_index.get_channel_by_name(session_factory, "channel_a")
            self.assertIsNotNone(channel)
            self.assertEqual(channel.message_id, 3)
            send_message.assert_not_awaited()

    async def test_missing_target_user_skips_notification(self) -> None:
        """未配置 target user 时不应发送消息。"""
        with tempfile.TemporaryDirectory() as temp_dir:
            session_factory = telegram_index.create_session_factory(
                Path(temp_dir) / "runtime.db"
            )
            telegram_index.upsert_channel(session_factory, "channel_b", 2)
            config_file = telegram_index.config.Config([], "", "", "", "")
            config_file.channels = ["channel_b"]
            telegram_index.config.config_user = ""

            with mock.patch.object(
                telegram_index.client.channel_monitor,
                "get_channel_latest_id",
                new=mock.AsyncMock(return_value=4),
            ), mock.patch.object(
                telegram_index.client.bot,
                "send_message_to_user",
                new=mock.AsyncMock(),
            ) as send_message:
                await telegram_index.fetch_and_store_latest_ids(
                    config_file,
                    session_factory,
                    "session_b",
                    send_notifications=True,
                )

            channel = telegram_index.get_channel_by_name(session_factory, "channel_b")
            self.assertIsNotNone(channel)
            self.assertEqual(channel.message_id, 4)
            send_message.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()