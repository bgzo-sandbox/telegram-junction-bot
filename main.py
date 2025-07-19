#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author : bGZo
@Date : 2025-07-20
@Links : https://github.com/bGZo
"""
import logging
import config
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

# 开启日志记录
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
# 减少 httpx 的日志输出，避免刷屏
logging.getLogger("httpx").setLevel(logging.WARNING)

async def echo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """这个处理器会响应所有私聊中的文本消息，并用同样的内容进行回复。"""
    user_text = update.message.text
    print(f"收到来自 {update.effective_user.first_name} 的消息: {user_text}")
    await update.message.reply_text(user_text)
    print(f"已回复: {user_text}")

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

if __name__ == "__main__":
    main()