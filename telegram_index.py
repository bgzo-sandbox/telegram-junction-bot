#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author : bGZo
@Date : 2025-08-12
@Links : https://github.com/bGZo
"""
import yaml
import asyncio

import demo.channel_monitor


class Config:
    def __init__(self, channels, api_id, api_hash, bot_token):
        self.channels = channels
        self.api_id = api_id
        self.api_hash = api_hash
        self.bot_token = bot_token

    def __repr__(self):
        return f"Config(channels={self.channels}, api_id={self.api_id}, api_hash={self.api_hash}, bot_token={self.bot_token})"

def get_config_list() -> Config:
    with open('config/channels.yaml', 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
        channels = config.get('channels', [])
        api_id = config.get('API_ID', '')
        api_hash = config.get('API_HASH', '')
        bot_token = config.get('BOT_TOKEN', '')
        return Config(channels, api_id, api_hash, bot_token)

async def main():
    config = get_config_list()
    print(f"读取配置:{config}")
    for channel_id in config.channels:
        print(f"获取频道 {channel_id} 的最新消息链接...")
        id = await demo.channel_monitor.get_channel_latest_id(channel_id)
        print(f"获取频道 {channel_id} 的最新消息链接为{id}")

if __name__ == "__main__":
    asyncio.run(main())
