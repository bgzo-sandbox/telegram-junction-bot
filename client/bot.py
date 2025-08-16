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

# 开启日志记录
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
# 减少 httpx 的日志输出，避免刷屏
logging.getLogger("httpx").setLevel(logging.WARNING)

async def echo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """这个处理器会响应所有私聊中的��本消息，并用同样的内容进行回复。"""
    user_text = update.message.text
    print(f"收到来自 {update.effective_user.first_name} 的消息: {user_text}")
    await update.message.reply_text(user_text)
    print(f"已回复: {user_text}")

async def send_message_to_user(user_id: str, message: str):
    application = (Application.builder()
                .proxy("socks5://192.168.31.20:10800")
               .token(config.BOT_TOKEN).build())
    await application.bot.send_message(chat_id=user_id, text=message)

def main() -> None:
    """启动机器人。"""
    print("正在启动机器人...")

    # 创建 Application 实例，暂时不配置代理
    application = Application.builder().token(config.BOT_TOKEN).build()

    # 添加消息处理器
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo_handler))

    # 启动机器人
    print("复读机器人已启动。按 Ctrl+C 停止。")
    application.run_polling()
    print("机器人已停止。")


async def hello():
    await send_message_to_user("@junction_bot_channel", "Hello world from bot!")


if __name__ == "__main__":
    # main()
    asyncio.run(hello())
