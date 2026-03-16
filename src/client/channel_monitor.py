#!/usr/bin/env python3
"""
Telegram频道最新消息URL获取脚本
需要先安装: pip install pyrogram
"""

import asyncio
from pyrogram import Client
import config.config

SESSION_NAME = "debug_local"  # 会话名称，可以随意取名

class TelegramChannelMonitor:
    def __init__(self, api_id, api_hash, session_name, proxy=None):
        # 创建客户端，支持代理
        if proxy:
            self.client = Client(session_name, api_id, api_hash, proxy=proxy)
            print(f"🔗 使用代理: {proxy['scheme']}://{proxy['hostname']}:{proxy['port']}")
        else:
            self.client = Client(session_name, api_id, api_hash)
            print("🔗 直连模式")

    async def get_latest_message_url(self, channel_name):
        try:
            # 确保channel_name格式正确
            if channel_name.startswith('@'):
                channel_name = channel_name[1:]

            # 启动客户端
            await self.client.start()

            # 获取频道最新消息
            async for message in self.client.get_chat_history(channel_name, limit=1):
                message_url = f"https://t.me/{channel_name}/{message.id}"
                print(f"✅ 获取成功: {message_url}")
                return message_url

            print(f"❌ 频道 {channel_name} 没有找到消息")
            return None

        except Exception as e:
            print(f"❌ 获取失败: {str(e)}")
            return None
        finally:
            # 停止客户端
            await self.client.stop()

    async def get_latest_message_id(self, channel_name):
        try:
            # 确保channel_name格式正确
            if channel_name.startswith('@'):
                channel_name = channel_name[1:]

            # 启动客户端
            await self.client.start()

            # 获取频道最新消息
            async for message in self.client.get_chat_history(channel_name, limit=1):
                message_id = message.id
                print(f"✅ 获取成功: {message.id}")
                return message.id

            print(f"❌ 频道 {channel_name} 没有找到消息")
            return None

        except Exception as e:
            print(f"❌ 获取失败: {str(e)}")
            return None
        finally:
            # 停止客户端
            await self.client.stop()

# 便捷函数，可以直接调用
async def get_channel_latest_url(channel_name, api_id=config.config.API_ID, api_hash=config.config.API_HASH, proxy=config.config.PROXY):
    monitor = TelegramChannelMonitor(api_id, api_hash, SESSION_NAME, proxy)
    return await monitor.get_latest_message_url(channel_name)

# 便捷函数，可以直接调用
async def get_channel_latest_id(channel_name, api_id=config.config.API_ID, api_hash=config.config.API_HASH, proxy=config.config.PROXY):
    monitor = TelegramChannelMonitor(api_id, api_hash, SESSION_NAME, proxy)
    return await monitor.get_latest_message_id(channel_name)


if __name__ == "__main__":
    asyncio.run(get_channel_latest_url("imbGZo"))
    asyncio.run(get_channel_latest_id("imbGZo"))
