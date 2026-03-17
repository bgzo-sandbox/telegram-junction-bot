#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""兼容旧入口，实际实现已迁移到 tg_junction.cli。"""

from tg_junction.cli import *  # noqa: F401,F403


if __name__ == "__main__":
    cli()
