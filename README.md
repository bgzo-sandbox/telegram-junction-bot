[![Contributors](https://img.shields.io/github/contributors/bGZo/playground.svg?style=for-the-badge)](https://github.com/bGZo/playground/graphs/contributors)
[![Forks](https://img.shields.io/github/forks/bGZo/playground.svg?style=for-the-badge)](https://github.com/bGZo/playground/network/members)
[![Stargazers](https://img.shields.io/github/stars/bGZo/playground.svg?style=for-the-badge)](https://github.com/bGZo/playground/stargazers)
[![Issues](https://img.shields.io/github/issues/bGZo/playground.svg?style=for-the-badge)](https://github.com/bGZo/playground/issues)
[![Licence](https://img.shields.io/github/license/bGZo/playground.svg?style=for-the-badge)](https://github.com/bGZo/playground/blob/template/LICENCE)
[![Telegram](https://img.shields.io/badge/-telegram-black.svg?style=for-the-badge&logo=telegram&colorB=555)](https://t.me/imbGZo)

# A Message Notifications Bot for Subscribe Channel 

This telegram bot is a replacement for @junction_bot.

Check what channels I was following via: https://github.com/bGZo/playground/blob/2025/08/telegram-index-bot-python/config/channels.yaml

> [!NOTE]
> The initial intention behind this project was to provide an open-source alternative to `@junction_bot`. Currently, the project is essentially a toy, as it only implements message notifications and completely lacks any secondary message processing logic (including message copying, etc.).


## Why

As a long-time Telegram user with countless channels, you have limited time and energy. You dislike RSSHUB's RSS subscription service because you might miss messages, and the content display isn't as intuitive as Telegram's.

Therefore, this project was born. It allows you to follow channels and receive updates in a more efficient way, ensuring you never miss important messages while enjoying a better user experience.

## Getting Started

### Run background

```shell
nohup /home/bgzo/workspaces/playground/telegram-index/.venv/bin/python /home/bgzo/workspaces/playground/telegram-index/telegram_index.py >> out.log 2>&1 &
```

```shell
ps aux | grep telegram_index.py
kill xxx
```

## Usage

<!-- TODO -->

## Contributing

Any contributions made are **greatly appreciated**.

If you have a suggestion that would make this better, please fork the repo and create a pull request. You can also simply open an issue with the tag "enhancement".
Don't forget to give the project a star! Thanks again!

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'feat(module):add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

Top contributors:

<a href="https://github.com/bGZo/playground/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=bGZo/playground" alt="contrib.rocks image" />
</a>

## License

All code is licensed under the AGPL-3.0 license. See `LICENSE` for more information.
