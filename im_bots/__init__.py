"""
im-bots: 通用 IM 机器人通知库

目前支持：
- 飞书（Lark）自定义机器人：im_bots.feishu.FeishuBot

未来可扩展：
- 企业微信机器人
- 钉钉机器人
- 微信公众号/小程序通知
"""

__version__ = "0.1.0"

from im_bots.feishu import FeishuBot

__all__ = ["FeishuBot"]
