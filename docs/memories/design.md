# 项目设计

## 前置要求：设计原则

1. 目标：给后续 agent 提供「可执行、可验证、可迭代」的上下文。
2. 要求：先做最小可用版本（MVP），不要过度设计；所有章节都要能直接映射为任务。

## 项目背景

这是一个 Telegram 频道消息跟踪器，旨在帮助用户高效地跟踪和管理他们感兴趣的 Telegram 频道的消息。通过这个项目，用户可以轻松地获取最新的频道消息，并且能够更好地组织和存储这些信息。

## 怎么做

Coincidentally, channel messages are uniquely named using numbers. Knowing the `id_new` of the latest message and the `id_old` of the last message, `id_new - id_old` represents the channel's messages within that time period.

Therefore, the key question becomes how to obtain the ID of the latest message from the channel. This question was raised in 2023: https://stackoverflow.com/questions/75516182/how-to-get-last-message-id-from-telegram-channel, and I'm using this project to answer it.

Currently, the API must be client-side, not bot-side, because bots have limitations (https://core.telegram.org/bots/api, unable to access messages from unjoined channels).

