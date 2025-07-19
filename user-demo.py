#!/usr/bin/env python3
"""
Telegram频道最新消息URL获取脚本
需要先安装: pip install pyrogram
"""

import asyncio
from pyrogram import Client
import sys


SESSION_NAME = "debug_local"  # 会话名称，可以随意取名


# 如果不需要代理，请设置为None
# PROXY = None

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
        """
        获取指定频道的最新消息URL

        Args:
            channel_name (str): 频道用户名，可以带@也可以不带

        Returns:
            str: 最新消息的URL，如果出错则返回None
        """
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


async def main():
    """主函数"""
    # 检查API配置
    if API_ID == "your_api_id" or API_HASH == "your_api_hash":
        print("❌ 请先配置API_ID和API_HASH")
        print("   1. 访问 https://my.telegram.org")
        print("   2. 登录你的Telegram账号")
        print("   3. 创建一个新的应用获取API ID和Hash")
        print("   4. 在脚本中替换API_ID和API_HASH的值")
        print("   5. 如需代理，请配置PROXY变量")
        return

    # 创建监控实例
    monitor = TelegramChannelMonitor(API_ID, API_HASH, SESSION_NAME, PROXY)

    # 如果有命令行参数，使用它作为频道名
    if len(sys.argv) > 1:
        channel_name = sys.argv[1]
        print(f"📡 正在获取频道 {channel_name} 的最新消息...")
        url = await monitor.get_latest_message_url(channel_name)
        if url:
            print(f"🔗 最新消息URL: {url}")
    else:
        # 交互模式
        print("🤖 Telegram频道最新消息URL获取器")
        print("📝 输入频道用户名（可以带@也可以不带）")
        print("💡 例如: durov 或 @durov")
        print("❌ 输入 'quit' 或 'exit' 退出")
        print("-" * 50)

        while True:
            try:
                channel_name = input("请输入频道名: ").strip()

                if channel_name.lower() in ['quit', 'exit', 'q']:
                    print("👋 再见！")
                    break

                if not channel_name:
                    print("⚠️ 请输入有效的频道名")
                    continue

                print(f"📡 正在获取频道 {channel_name} 的最新消息...")
                url = await monitor.get_latest_message_url(channel_name)

                if url:
                    print(f"🔗 最新消息URL: {url}")
                    print("-" * 50)
                else:
                    print("❌ 获取失败，请检查频道名是否正确")
                    print("-" * 50)

            except KeyboardInterrupt:
                print("\n👋 用户中断，退出程序")
                break
            except Exception as e:
                print(f"❌ 发生错误: {str(e)}")


# 便捷函数，可以直接调用
async def get_channel_latest_url(channel_name, api_id=API_ID, api_hash=API_HASH, proxy=PROXY):
    """
    便捷函数：获取频道最新消息URL

    Args:
        channel_name (str): 频道用户名
        api_id (str): Telegram API ID
        api_hash (str): Telegram API Hash
        proxy (dict): 代理配置

    Returns:
        str: 最新消息URL
    """
    monitor = TelegramChannelMonitor(api_id, api_hash, SESSION_NAME, proxy)
    return await monitor.get_latest_message_url(channel_name)



async def send_meesage():
    async with Client("my_bot", bot_token="7731541553:AAFR0bfTLAO3PYJ2o-UKwRtYjeFE7gurNQ8", proxy=PROXY) as app:
        # 替换为目标用户的 user_id 或 username（如 "durov" 或 123456789）
        target = "uarevina"
        await app.send_message(target, "你好，这是一条来自 Pyrogram Bot 的消息！")
        print("消息已发送")


if __name__ == "__main__":
    # 检查是否安装了pyrogram
    # try:
    #     import pyrogram
    # except ImportError:
    #     print("❌ 请先安装pyrogram: pip install pyrogram")
    #     sys.exit(1)

    # 运行主程序
    # asyncio.run(main())
    asyncio.run(send_meesage())