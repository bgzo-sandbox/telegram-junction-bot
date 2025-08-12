#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author : bGZo
@Date : 2025-08-10
@Links : https://github.com/bGZo
"""

from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

from config import config


async def hello(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(f'Hello {update.effective_user.first_name}')

async def print_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    print(f"收到消息：{update.message.text}")


if __name__ == '__main__':
    # proxy = "http://192.168.31.20:10800"
    sock5 = "socks5://192.168.31.20:10800"
    app = ApplicationBuilder().token(config.BOT_TOKEN).proxy(sock5).get_updates_proxy(sock5).build()
    app.add_handler(CommandHandler("hello", hello))
    app.add_handler(MessageHandler(filters.ALL, print_message))

    app.run_polling()
