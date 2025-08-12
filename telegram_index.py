#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author : bGZo
@Date : 2025-08-12
@Links : https://github.com/bGZo
"""
from typing import List, Any

import yaml
import asyncio
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

import client.channel_monitor
import client.bot
import config.config as config_file

# 定义数据库连接
engine = create_engine('sqlite:///demo.db', echo=True)
Base = declarative_base()

# 定义一个示例模型（表）
class Channel(Base):
    __tablename__ = 'channel_lastest_id'
    id = Column(Integer, primary_key=True)
    name = Column(String)
    message_id = Column(Integer)

# 创建表
Base.metadata.create_all(engine)

# 创建会话
Session = sessionmaker(bind=engine)
session = Session()

def init_db():
    pass

def create_table():
    pass

def insert_channel(name, message_id):
    new_user = Channel(name=name, message_id=message_id)
    session.add(new_user)
    session.commit()

def query_all_channel():
    return session.query(Channel).all()

def query_by_name(name:str) -> list[type[Channel]]:
    return session.query(Channel).filter(Channel.name == name).all()

def update_channel(channel_id, message_id):
    channel = session.query(Channel).filter(Channel.id == channel_id).first()
    if channel:
        channel.message_id = message_id
        session.commit()
# 数据库操作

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

async def init_database(channels: List[str]):
    for channel_id in channels:
        # 检查是否已存在该频道
        existing_channel = session.query(Channel).filter(Channel.name == channel_id).first()
        if not existing_channel:
            message_id = await client.channel_monitor.get_channel_latest_id(channel_id)
            # 如果不存在，则插入新频道
            insert_channel(name=channel_id, message_id=message_id)

async def fetch_and_store_latest_ids(config: Config):
    for channel_id in config.channels:
        latest_id = await client.channel_monitor.get_channel_latest_id(channel_id)
        print(f"频道 {channel_id} 的最新消息 ID: {latest_id}")

        channel_list = query_by_name(channel_id)
        if not channel_list:
            print(f"频道 {channel_id} 不存在，正在插入...")
            insert_channel(name=channel_id, message_id=latest_id)
            continue
        else:
            old_id = channel_list[0].message_id
            if old_id != latest_id:
                print(f"频道 {channel_id} 的历史消息ID: {old_id}，最新消息ID: {latest_id}")
                print(f"遍历输出区间: [{old_id+1}, {latest_id}]：")
                for msg_id in range(old_id+1, latest_id+1):
                    notification_url = f"http://t.me/{channel_id}/{msg_id}"
                    # print(notification_url)
                    await client.bot.send_message_to_user(config_file.config_user, notification_url)
                # 更新数据库中的最新消息 ID
                update_channel(channel_id, latest_id)
                print(f"已更新频道 {channel_id} 的最新消息 ID 为 {latest_id}")
                await client.bot.send_message_to_user(config_file.config_user, f"已更新频道 {channel_id} 的最新消息 ID 为 {latest_id}")

async def main():
    config = get_config_list()
    print(f"读取配置:{config}, 初始化数据库")
    await init_database(config.channels)
    while True:
        await fetch_and_store_latest_ids(config)
        await asyncio.sleep(1800)  # 1800秒=30分钟

if __name__ == "__main__":
    asyncio.run(main())
