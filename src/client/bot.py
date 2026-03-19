#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""机器人消息发送与管理命令处理。
@Author : bGZo
@Date : 2025-07-20
@Links : https://github.com/bGZo
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Awaitable, Callable, Optional, Sequence

import config.config as config
from telegram import Update
from telegram import BotCommand
from telegram.ext import Application, CommandHandler, ContextTypes

LOGGER = logging.getLogger(__name__)


def build_command_menu() -> list[BotCommand]:
    """构建机器人命令菜单。"""
    return [
        BotCommand("start", "检查服务是否在线"),
        BotCommand("version", "查看当前版本与启动时间"),
        BotCommand("status", "查看当前索引状态"),
        BotCommand("add", "添加频道: /add <频道链接>"),
        BotCommand("remove", "移除频道: /remove <频道链接>"),
    ]


async def configure_command_menu(application: Application) -> None:
    """向 Telegram 注册机器人命令菜单。"""
    await application.bot.set_my_commands(build_command_menu())


def is_admin_user(user_id: int, admin_list: Sequence[int]) -> bool:
    """判断指定用户是否在管理员白名单中。"""
    return user_id in set(admin_list)


@dataclass(slots=True)
class CommandRuntime:
    """命令处理所需的运行时依赖。"""

    app_version: str
    started_at: datetime
    get_status_text: Callable[[], str]
    add_channel: Optional[Callable[[str], Awaitable[str]]] = None
    remove_channel: Optional[Callable[[str], Awaitable[str]]] = None


def _extract_user_id(update: Update) -> int | None:
    """从 update 中提取用户 ID。"""
    if update.effective_user is None:
        return None
    return update.effective_user.id


async def _ensure_admin(update: Update) -> bool:
    """校验命令调用者是否为管理员。"""
    user_id = _extract_user_id(update)
    if user_id is None:
        return False
    if is_admin_user(user_id, config.config_admin_list):
        return True

    if update.message is not None:
        await update.message.reply_text("无权限：仅管理员可执行该命令")
    return False


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理 /start 命令，返回服务在线状态。"""
    del context
    if not await _ensure_admin(update):
        return
    if update.message is not None:
        await update.message.reply_text("服务在线：tg_junction 正在执行")


async def version_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理 /version 命令，返回版本信息。"""
    if not await _ensure_admin(update):
        return
    runtime: CommandRuntime = context.application.bot_data["runtime"]
    started_at = runtime.started_at.strftime("%Y-%m-%d %H:%M:%S")
    if update.message is not None:
        await update.message.reply_text(
            f"版本: {runtime.app_version}\n启动时间: {started_at}"
        )


async def status_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理 /status 命令，返回当前系统状态。"""
    if not await _ensure_admin(update):
        return
    runtime: CommandRuntime = context.application.bot_data["runtime"]
    status_text = runtime.get_status_text()
    if update.message is not None:
        await update.message.reply_text(status_text)


async def add_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理 /add 命令，添加频道并写入配置。"""
    if not await _ensure_admin(update):
        return
    runtime: CommandRuntime = context.application.bot_data["runtime"]
    if runtime.add_channel is None:
        if update.message is not None:
            await update.message.reply_text("当前运行模式未启用 /add")
        return
    if not context.args:
        if update.message is not None:
            await update.message.reply_text("用法: /add <频道链接>")
        return

    result = await runtime.add_channel(context.args[0])
    if update.message is not None:
        await update.message.reply_text(result)


async def remove_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """处理 /remove 命令，从数据库移除频道。"""
    if not await _ensure_admin(update):
        return
    runtime: CommandRuntime = context.application.bot_data["runtime"]
    if runtime.remove_channel is None:
        if update.message is not None:
            await update.message.reply_text("当前运行模式未启用 /remove")
        return
    if not context.args:
        if update.message is not None:
            await update.message.reply_text("用法: /remove <频道链接>")
        return

    result = await runtime.remove_channel(context.args[0])
    if update.message is not None:
        await update.message.reply_text(result)


def create_command_application(runtime: CommandRuntime) -> Application:
    """构建带管理员命令处理器的 Telegram Application。"""
    application = Application.builder().token(config.BOT_TOKEN).build()
    application.bot_data["runtime"] = runtime
    application.add_handler(CommandHandler("start", start_handler))
    application.add_handler(CommandHandler("version", version_handler))
    application.add_handler(CommandHandler("status", status_handler))
    application.add_handler(CommandHandler("add", add_handler))
    application.add_handler(CommandHandler("remove", remove_handler))
    return application


async def send_message_to_user(user_id: int | str, message: str) -> None:
    """向目标用户发送消息。"""
    application = Application.builder().token(config.BOT_TOKEN).build()
    await application.bot.send_message(chat_id=user_id, text=message)


async def broadcast_to_admins(message: str) -> list[int]:
    """向管理员列表广播消息，返回发送失败的管理员 ID 列表。"""
    failed_admins: list[int] = []
    for admin_id in config.config_admin_list:
        try:
            await send_message_to_user(admin_id, message)
        except Exception:
            LOGGER.exception("发送管理员通知失败: %s", admin_id)
            failed_admins.append(admin_id)
    return failed_admins
