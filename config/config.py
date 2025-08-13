#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
@Author : bGZo
@Date : 2025-07-19
@Links : https://github.com/bGZo
"""
class Config:
    def __init__(self, channels, api_id, api_hash, bot_token, target_user=None):
        self.channels = channels
        self.api_id = api_id
        self.api_hash = api_hash
        self.bot_token = bot_token
        self.target_user = target_user

    def __repr__(self):
        return f"Config(channels={self.channels}, api_id={self.api_id}, api_hash={self.api_hash}, bot_token={self.bot_token}, target_user={self.target_user})"

# 配置信息，从配置中初始化，不再硬编码
API_ID = ""  # 从 https://my.telegram.org 获取
API_HASH = ""  # 从 https://my.telegram.org 获取
BOT_TOKEN = ""
config_user=""

# 代理信息，如果需要代理，请填写代理地址和端口
sock5_proxy = "socks5://192.168.31.20:10800"
http_proxy = "http://192.168.31.20:10800"
PROXY = {
    "url": "socks5://192.168.31.20:10800",
    "scheme": "socks5",  # 可选: "socks5", "socks4", "http"
    "hostname": "192.168.31.20",  # 代理服务器地址
    "port": 10800,  # 代理端口
    "username": None,  # 用户名（可选）
    "password": None,  # 密码（可选）
}