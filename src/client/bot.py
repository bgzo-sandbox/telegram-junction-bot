#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author : bGZo
@Date : 2025-07-20
@Links : https://github.com/bGZo
"""
import asyncio
import logging

import config.config as config
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

LOGGER = logging.getLogger(__name__)

async def echo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """响应私聊文本消息并回显。"""
    user_text = update.message.text
    LOGGER.info("收到来自 %s 的消息", update.effective_user.first_name)
    await update.message.reply_text(user_text)
    LOGGER.info("回显消息发送完成")

async def send_message_to_user(user_id: str, message: str):
    """向目标用户发送消息。"""
    application = (Application.builder()
                .proxy("socks5://192.168.31.20:10800")
               .token(config.BOT_TOKEN).build())
    await application.bot.send_message(chat_id=user_id, text=message)

def main() -> None:
    """启动机器人。"""
    LOGGER.info("正在启动机器人")

    # 创建 Application 实例，暂时不配置代理
    application = Application.builder().token(config.BOT_TOKEN).build()

    # 添加消息处理器
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo_handler))

    # 启动机器人
    LOGGER.info("复读机器人已启动，按 Ctrl+C 停止")
    application.run_polling()
    LOGGER.info("机器人已停止")


async def hello():
    """手动发送一条测试消息。"""
    await send_message_to_user("@junction_bot_channel", "Hello world from bot!")


if __name__ == "__main__":
    # main()
    asyncio.run(hello())
