#!/usr/bin/env python3
"""Telegram 频道最新消息获取工具。"""

import asyncio
import logging
from typing import Optional

from pyrogram import Client

import config.config

LOGGER = logging.getLogger(__name__)
DEFAULT_SESSION_NAME = "default_session"

class TelegramChannelMonitor:
    """封装 Pyrogram 客户端并读取频道最新消息。"""

    def __init__(
        self,
        api_id: str,
        api_hash: str,
        session_name: str,
        proxy: Optional[dict] = None,
    ) -> None:
        self.session_name = session_name
        if proxy:
            self.client = Client(session_name, api_id, api_hash, proxy=proxy)
            LOGGER.info(
                "使用代理 %s://%s:%s 启动会话 %s",
                proxy["scheme"],
                proxy["hostname"],
                proxy["port"],
                session_name,
            )
        else:
            self.client = Client(session_name, api_id, api_hash)
            LOGGER.info("直连模式启动会话 %s", session_name)

    async def get_latest_message_url(self, channel_name: str) -> Optional[str]:
        """返回频道最新消息链接。"""
        try:
            if channel_name.startswith("@"):
                channel_name = channel_name[1:]

            await self.client.start()
            async for message in self.client.get_chat_history(channel_name, limit=1):
                message_url = f"https://t.me/{channel_name}/{message.id}"
                LOGGER.info("获取频道 %s 最新链接成功", channel_name)
                return message_url

            LOGGER.warning("频道 %s 没有找到消息", channel_name)
            return None
        except Exception:
            LOGGER.exception("获取频道 %s 最新链接失败", channel_name)
            return None
        finally:
            await self.client.stop()

    async def get_latest_message_id(self, channel_name: str) -> Optional[int]:
        """返回频道最新消息 ID。"""
        try:
            if channel_name.startswith("@"):
                channel_name = channel_name[1:]

            await self.client.start()
            async for message in self.client.get_chat_history(channel_name, limit=1):
                LOGGER.info("获取频道 %s 最新消息 ID 成功", channel_name)
                return message.id

            LOGGER.warning("频道 %s 没有找到消息", channel_name)
            return None
        except Exception:
            LOGGER.exception("获取频道 %s 最新消息 ID 失败", channel_name)
            return None
        finally:
            await self.client.stop()

    async def get_channel_metadata(self, channel_name: str) -> tuple[str, Optional[int]]:
        """返回频道名称与最新消息 ID。"""
        try:
            if channel_name.startswith("@"):
                channel_name = channel_name[1:]

            await self.client.start()
            chat = await self.client.get_chat(channel_name)
            channel_title = chat.title or channel_name

            latest_id: Optional[int] = None
            async for message in self.client.get_chat_history(channel_name, limit=1):
                latest_id = message.id
                break

            LOGGER.info("获取频道 %s 元数据成功", channel_name)
            return channel_title, latest_id
        except Exception:
            LOGGER.exception("获取频道 %s 元数据失败", channel_name)
            raise
        finally:
            await self.client.stop()


async def get_channel_latest_url(
    channel_name: str,
    api_id: str = config.config.API_ID,
    api_hash: str = config.config.API_HASH,
    proxy: Optional[dict] = config.config.PROXY,
    session_name: str = DEFAULT_SESSION_NAME,
) -> Optional[str]:
    """便捷函数，返回频道最新消息链接。"""
    monitor = TelegramChannelMonitor(api_id, api_hash, session_name, proxy)
    return await monitor.get_latest_message_url(channel_name)


async def get_channel_latest_id(
    channel_name: str,
    api_id: str = config.config.API_ID,
    api_hash: str = config.config.API_HASH,
    proxy: Optional[dict] = config.config.PROXY,
    session_name: str = DEFAULT_SESSION_NAME,
) -> Optional[int]:
    """便捷函数，返回频道最新消息 ID。"""
    monitor = TelegramChannelMonitor(api_id, api_hash, session_name, proxy)
    return await monitor.get_latest_message_id(channel_name)


async def get_channel_metadata(
    channel_name: str,
    api_id: str = config.config.API_ID,
    api_hash: str = config.config.API_HASH,
    proxy: Optional[dict] = config.config.PROXY,
    session_name: str = DEFAULT_SESSION_NAME,
) -> tuple[str, Optional[int]]:
    """便捷函数，返回频道名称与最新消息 ID。"""
    monitor = TelegramChannelMonitor(api_id, api_hash, session_name, proxy)
    return await monitor.get_channel_metadata(channel_name)


if __name__ == "__main__":
    asyncio.run(get_channel_latest_url("imbGZo"))
    asyncio.run(get_channel_latest_id("imbGZo"))
