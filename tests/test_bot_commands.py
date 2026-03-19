"""机器人管理员命令测试。"""

from __future__ import annotations

import sys
import unittest
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

import config.config as config
from client import bot


class BotCommandTests(unittest.IsolatedAsyncioTestCase):
    """验证管理员命令鉴权与响应。"""

    async def asyncSetUp(self) -> None:
        self.original_admins = list(config.config_admin_list)

    async def asyncTearDown(self) -> None:
        config.config_admin_list = self.original_admins

    def _build_update(self, user_id: int):
        message = SimpleNamespace(reply_text=mock.AsyncMock())
        return SimpleNamespace(
            effective_user=SimpleNamespace(id=user_id),
            message=message,
        )

    def _build_context(self, runtime: bot.CommandRuntime):
        application = SimpleNamespace(bot_data={"runtime": runtime})
        return SimpleNamespace(application=application)

    async def test_start_command_rejects_non_admin(self) -> None:
        """非管理员执行 start 应被拒绝。"""
        config.config_admin_list = [1001]
        update = self._build_update(2002)
        context = self._build_context(
            bot.CommandRuntime(
                app_version="0.1.0",
                started_at=datetime(2026, 3, 18, 9, 0, 0),
                get_status_text=lambda: "status",
            )
        )

        await bot.start_handler(update, context)

        update.message.reply_text.assert_awaited_once_with(
            "无权限：仅管理员可执行该命令"
        )

    async def test_start_command_accepts_admin(self) -> None:
        """管理员执行 start 应返回在线状态。"""
        config.config_admin_list = [1001]
        update = self._build_update(1001)
        context = self._build_context(
            bot.CommandRuntime(
                app_version="0.1.0",
                started_at=datetime(2026, 3, 18, 9, 0, 0),
                get_status_text=lambda: "status",
            )
        )

        await bot.start_handler(update, context)

        update.message.reply_text.assert_awaited_once_with(
            "服务在线：tg_junction 正在执行"
        )

    async def test_version_command_outputs_version_and_started_at(self) -> None:
        """管理员执行 version 应返回版本与启动时间。"""
        config.config_admin_list = [1001]
        update = self._build_update(1001)
        context = self._build_context(
            bot.CommandRuntime(
                app_version="0.9.1",
                started_at=datetime(2026, 3, 18, 9, 30, 0),
                get_status_text=lambda: "status",
            )
        )

        await bot.version_handler(update, context)

        update.message.reply_text.assert_awaited_once()
        payload = update.message.reply_text.await_args.args[0]
        self.assertIn("版本: 0.9.1", payload)
        self.assertIn("启动时间: 2026-03-18 09:30:00", payload)

    async def test_status_command_outputs_runtime_status(self) -> None:
        """管理员执行 status 应返回状态文本。"""
        config.config_admin_list = [1001]
        update = self._build_update(1001)
        context = self._build_context(
            bot.CommandRuntime(
                app_version="0.1.0",
                started_at=datetime(2026, 3, 18, 9, 0, 0),
                get_status_text=lambda: "系统状态\n已索引频道数量: 3",
            )
        )

        await bot.status_handler(update, context)

        update.message.reply_text.assert_awaited_once_with(
            "系统状态\n已索引频道数量: 3"
        )

    async def test_add_command_requires_argument(self) -> None:
        """add 命令缺少参数时应返回用法提示。"""
        config.config_admin_list = [1001]
        update = self._build_update(1001)
        context = self._build_context(
            bot.CommandRuntime(
                app_version="0.1.0",
                started_at=datetime(2026, 3, 18, 9, 0, 0),
                get_status_text=lambda: "status",
                add_channel=mock.AsyncMock(return_value="ok"),
            )
        )
        context.args = []

        await bot.add_handler(update, context)

        update.message.reply_text.assert_awaited_once_with("用法: /add <频道链接>")

    async def test_add_command_calls_runtime_callback(self) -> None:
        """add 命令应调用运行时回调并回复结果。"""
        config.config_admin_list = [1001]
        update = self._build_update(1001)
        add_callback = mock.AsyncMock(return_value="添加成功")
        context = self._build_context(
            bot.CommandRuntime(
                app_version="0.1.0",
                started_at=datetime(2026, 3, 18, 9, 0, 0),
                get_status_text=lambda: "status",
                add_channel=add_callback,
            )
        )
        context.args = ["https://t.me/new_channel"]

        await bot.add_handler(update, context)

        add_callback.assert_awaited_once_with("https://t.me/new_channel")
        update.message.reply_text.assert_awaited_once_with("添加成功")

    async def test_remove_command_calls_runtime_callback(self) -> None:
        """remove 命令应调用运行时回调并回复结果。"""
        config.config_admin_list = [1001]
        update = self._build_update(1001)
        remove_callback = mock.AsyncMock(return_value="移除成功")
        context = self._build_context(
            bot.CommandRuntime(
                app_version="0.1.0",
                started_at=datetime(2026, 3, 18, 9, 0, 0),
                get_status_text=lambda: "status",
                remove_channel=remove_callback,
            )
        )
        context.args = ["https://t.me/old_channel"]

        await bot.remove_handler(update, context)

        remove_callback.assert_awaited_once_with("https://t.me/old_channel")
        update.message.reply_text.assert_awaited_once_with("移除成功")


class AdminHelperTests(unittest.TestCase):
    """验证管理员判定函数。"""

    def test_is_admin_user(self) -> None:
        """管理员列表命中时应返回 True。"""
        self.assertTrue(bot.is_admin_user(1001, [1001, 1002]))
        self.assertFalse(bot.is_admin_user(1003, [1001, 1002]))

    def test_build_command_menu_contains_required_commands(self) -> None:
        """命令菜单应包含核心管理命令。"""
        commands = bot.build_command_menu()
        names = [item.command for item in commands]
        self.assertEqual(
            names,
            ["start", "version", "status", "add", "remove"],
        )


class CommandMenuTests(unittest.IsolatedAsyncioTestCase):
    """验证命令菜单注册。"""

    async def test_configure_command_menu_calls_set_my_commands(self) -> None:
        """应调用 Telegram API 注册命令菜单。"""
        set_commands = mock.AsyncMock()
        application = SimpleNamespace(bot=SimpleNamespace(set_my_commands=set_commands))

        await bot.configure_command_menu(application)

        set_commands.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
