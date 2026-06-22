#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试飞书机器人通知功能

用法：
    python tests/test_feishu.py
    python tests/test_feishu.py /path/to/image.png

会从当前目录的 .env 文件加载配置（如果存在）。
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT_DIR / ".env")
except ImportError:
    pass

from im_bots.feishu import FeishuBot


def main():
    print("=== 飞书机器人配置检查 ===")
    bot = FeishuBot()
    print(f"WEBHOOK_URL: {'已配置' if bot.enabled else '未配置'}")
    print(f"APP_ID: {'已配置' if bot._app_id else '未配置'}")
    print(f"APP_SECRET: {'已配置' if bot._app_secret else '未配置'}")
    print(f"能否上传图片: {bot.can_upload_image}")
    print()

    if not bot.enabled:
        print("❌ 未配置 FEISHU_WEBHOOK_URL，无法发送消息")
        print("请在 .env 中添加：")
        print("  FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxxxx")
        return 1

    if not bot.can_upload_image:
        print("⚠️ 未配置 FEISHU_APP_ID / FEISHU_APP_SECRET，图片消息会降级为文字")

    print("=== 测试文字消息 ===")
    ok = bot.send_text(
        "飞书机器人测试",
        "这是来自 im-bots 的测试消息。\n"
        "如果收到本条消息，说明文字通知功能正常。"
    )
    print("文字消息:", "✅ 发送成功" if ok else "❌ 发送失败")

    image_path = sys.argv[1] if len(sys.argv) > 1 else None
    if image_path:
        print()
        print(f"=== 测试图片消息: {image_path} ===")
        ok = bot.send_image_with_text(
            image_path,
            "飞书图片测试",
            "这是带图片的测试消息，二维码应显示在下方。"
        )
        print("图片消息:", "✅ 发送成功" if ok else "❌ 发送失败")

    print()
    print("测试完成")
    return 0


if __name__ == "__main__":
    sys.exit(main())
