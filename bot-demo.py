#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author : bGZo
@Date : 2025-07-19
@Links : https://github.com/bGZo
"""
import asyncio

from pyrogram import Client

import config

async def send_meesage():
    async with Client("my_bot",

                      bot_token=config.BOT_TOKEN, proxy=config.PROXY) as app:
        target = "uarevina"
        await app.send_message(target, "你好，这是一条来自 Pyrogram Bot 的消息！")
        print("消息已发送")

if __name__ == "__main__":
    asyncio.run(send_meesage())