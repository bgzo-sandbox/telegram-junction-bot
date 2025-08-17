#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author : bGZo
@Date : 2025-08-12
@Links : https://github.com/bGZo
"""
import os
from typing import List

import yaml
import asyncio
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

import client.channel_monitor
import client.bot
import config.config as config

# 定义数据库连接
engine = create_engine('sqlite:///demo.db', echo=True)
Base = declarative_base()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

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

def update_channel(channel_name, message_id):
    channel = session.query(Channel).filter(Channel.name == channel_name).first()
    if channel:
        channel.message_id = message_id
        session.commit()
# 数据库操作

def get_config_list() -> config.Config:
    with open(os.path.join(BASE_DIR, 'config', 'channels.yaml'), 'r', encoding='utf-8') as f1:
        config_file = yaml.safe_load(f1)
        channels = config_file.get('channels', [])
        with open(os.path.join(BASE_DIR, 'config', 'secert.yaml'), 'r', encoding='utf-8') as f2:
            config_file = yaml.safe_load(f2)
            api_id = config_file.get('API_ID', '')
            api_hash = config_file.get('API_HASH', '')
            bot_token = config_file.get('BOT_TOKEN', '')
            target_user = config_file.get('TARGET_USER', '')
        return config.Config(channels, api_id, api_hash, bot_token, target_user)

async def init_database(channels: List[str]):
    for channel_id in channels:
        # 检查是否已存在该频道
        existing_channel = session.query(Channel).filter(Channel.name == channel_id).first()
        if not existing_channel:
            message_id = await client.channel_monitor.get_channel_latest_id(channel_id)
            # 如果不存在，则插入新频道
            insert_channel(name=channel_id, message_id=message_id)

async def fetch_and_store_latest_ids(config_file: config.Config):
    for channel_id in config_file.channels:
        try:
            latest_id = await client.channel_monitor.get_channel_latest_id(channel_id)
            print(f"频道 {channel_id} 的最新消息 ID: {latest_id}")
        except Exception as e:
            print(f"获取频道 {channel_id} 最新消息ID失败: {e}")
            continue

        channel_list = query_by_name(channel_id)
        if not channel_list:
            print(f"频道 {channel_id} 不存在，正在插入...")
            insert_channel(name=channel_id, message_id=latest_id)
            continue
        else:
            old_id = channel_list[0].message_id
            if old_id != latest_id:
                print(f"得到 {channel_id} 的历史消息ID: {old_id}，最新消息ID: {latest_id}")
                print(f"遍历输出区间: [{old_id+1}, {latest_id}]：")
                for msg_id in range(old_id+1, latest_id+1):
                    notification_url = f"http://t.me/{channel_id}/{msg_id}"
                    try:
                        await client.bot.send_message_to_user(config.config_user, notification_url)
                    except Exception as e:
                        print(f"发送消息到用户失败: {e}")
                        continue
                # 更新数据库中的最新消息 ID
                update_channel(channel_id, latest_id)
                print(f"已更新频道 {channel_id} 的最新消息 ID 为 {latest_id}")

def init_config(target: config.Config):
    config.API_ID = target.api_id
    config.API_HASH = target.api_hash
    config.BOT_TOKEN = target.bot_token
    config.config_user = target.target_user

async def main():
    config_file = get_config_list()
    init_config(config_file)
    print(f"读取配置:{config}, 初始化数据库")
    await init_database(config_file.channels)
    while True:
        try:
            await fetch_and_store_latest_ids(config_file)
        except Exception as e:
            print(f"主循环异常: {e}")
        # 每小时检查一次频道最新消息 ID
        await asyncio.sleep(3600)

if __name__ == "__main__":
    asyncio.run(main())
