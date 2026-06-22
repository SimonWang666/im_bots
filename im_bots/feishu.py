#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
飞书（Lark）自定义机器人通知模块

支持：
- 文本消息
- Markdown / 富文本卡片
- 图片消息（需配置 App ID / App Secret 获取 image_key）

用法：
    from im_bots.feishu import FeishuBot

    bot = FeishuBot(
        webhook_url="https://open.feishu.cn/open-apis/bot/v2/hook/...",
        app_id="cli_...",
        app_secret="...",
    )
    bot.send_text("标题", "内容")
    bot.send_image_with_text("/path/to/qrcode.png", "请扫码", "说明文字")
"""

import logging
import os
import time
from pathlib import Path
from typing import Optional

import httpx

logger = logging.getLogger("im_bots.feishu")


class FeishuBot:
    """飞书自定义机器人封装"""

    def __init__(
        self,
        webhook_url: Optional[str] = None,
        app_id: Optional[str] = None,
        app_secret: Optional[str] = None,
    ):
        """
        初始化飞书机器人。

        参数优先级：显式传入 > 环境变量 > 空字符串。
        """
        self._webhook_url = webhook_url if webhook_url is not None else os.getenv("FEISHU_WEBHOOK_URL", "")
        self._app_id = app_id if app_id is not None else os.getenv("FEISHU_APP_ID", "")
        self._app_secret = app_secret if app_secret is not None else os.getenv("FEISHU_APP_SECRET", "")
        self._app_access_token: Optional[str] = None
        self._token_expire_at = 0

    @property
    def enabled(self) -> bool:
        return bool(self._webhook_url)

    @property
    def can_upload_image(self) -> bool:
        return bool(self._app_id and self._app_secret)

    def _ensure_app_access_token(self) -> Optional[str]:
        """获取/刷新自建应用的 app_access_token（用于上传图片）"""
        if self._app_access_token and time.time() < self._token_expire_at - 60:
            return self._app_access_token

        if not self.can_upload_image:
            logger.warning("缺少 app_id 或 app_secret，无法上传图片")
            return None

        try:
            resp = httpx.post(
                "https://open.feishu.cn/open-apis/auth/v3/app_access_token/internal",
                json={"app_id": self._app_id, "app_secret": self._app_secret},
                timeout=20.0,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                logger.error("获取飞书 app_access_token 失败: %s", data)
                return None
            self._app_access_token = data.get("app_access_token")
            expire = data.get("expire", 7200)
            self._token_expire_at = time.time() + expire
            return self._app_access_token
        except Exception as e:
            logger.error("获取飞书 app_access_token 异常: %s", e)
            return None

    def upload_image(self, image_path: str) -> Optional[str]:
        """上传本地图片到飞书，返回 image_key"""
        token = self._ensure_app_access_token()
        if not token:
            return None

        path = Path(image_path)
        if not path.exists():
            logger.error("图片不存在: %s", image_path)
            return None

        try:
            with open(path, "rb") as f:
                image_bytes = f.read()

            ext = path.suffix.lower()
            mime = {
                ".png": "image/png",
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".gif": "image/gif",
                ".webp": "image/webp",
            }.get(ext, "image/png")

            resp = httpx.post(
                "https://open.feishu.cn/open-apis/im/v1/images",
                headers={"Authorization": f"Bearer {token}"},
                data={"image_type": "message"},
                files={"image": (path.name, image_bytes, mime)},
                timeout=30.0,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                logger.error("上传飞书图片失败: %s", data)
                return None
            image_key = data.get("data", {}).get("image_key")
            logger.info("飞书图片上传成功: %s", image_key)
            return image_key
        except Exception as e:
            logger.error("上传飞书图片异常: %s", e)
            return None

    def send_text(self, title: str, content: str) -> bool:
        """发送文本消息"""
        return self._send_webhook({
            "msg_type": "text",
            "content": {"text": f"{title}\n\n{content}"},
        })

    def send_markdown(self, title: str, content: str) -> bool:
        """发送 Markdown 卡片消息"""
        return self._send_webhook({
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                },
                "elements": [
                    {"tag": "div", "text": {"tag": "lark_md", "content": content}}
                ],
            },
        })

    def send_image(self, image_path: str, title: Optional[str] = None) -> bool:
        """发送纯图片消息"""
        image_key = self.upload_image(image_path)
        if not image_key:
            logger.warning("图片上传失败，降级发送文字通知")
            return self.send_text(title or "通知", f"图片发送失败，请查看本地文件: {image_path}")

        return self._send_webhook({
            "msg_type": "image",
            "content": {"image_key": image_key},
        })

    def send_image_with_text(self, image_path: str, title: str, content: str) -> bool:
        """发送包含图片 + 文字的富文本消息"""
        image_key = self.upload_image(image_path)
        if not image_key:
            logger.warning("图片上传失败，降级发送文字通知")
            return self.send_text(title, content)

        return self._send_webhook({
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {"tag": "plain_text", "content": title},
                },
                "elements": [
                    {"tag": "div", "text": {"tag": "lark_md", "content": content}},
                    {"tag": "img", "img_key": image_key, "alt": {"tag": "plain_text", "content": "图片"}},
                ],
            },
        })

    def _send_webhook(self, payload: dict) -> bool:
        """调用飞书自定义机器人 webhook"""
        if not self.enabled:
            logger.debug("未配置 webhook_url，跳过飞书通知")
            return False

        try:
            resp = httpx.post(
                self._webhook_url,
                json=payload,
                timeout=20.0,
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != 0:
                logger.error("飞书 webhook 返回错误: %s", data)
                return False
            logger.info("飞书消息发送成功")
            return True
        except Exception as e:
            logger.error("飞书 webhook 调用失败: %s", e)
            return False
