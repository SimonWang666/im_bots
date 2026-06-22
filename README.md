# im-bots

通用 IM 机器人通知库，支持飞书、企业微信、钉钉等多种通知渠道。

目前实现：
- ✅ 飞书（Lark）自定义机器人：文本、Markdown、图片

## 安装

```bash
pip install -e /Users/jingangwangsangou/yl_code/im-bots
```

## 飞书机器人

### 配置

需要以下三项：

- `FEISHU_WEBHOOK_URL`：自定义机器人 webhook 地址
- `FEISHU_APP_ID`：飞书自建应用 ID（图片上传需要）
- `FEISHU_APP_SECRET`：飞书自建应用 Secret（图片上传需要）

图片上传还需要在飞书开发者后台开启「机器人」能力，并申请 `im:resource:upload` 权限。

### 用法

```python
from im_bots.feishu import FeishuBot

bot = FeishuBot()
# 或显式传参
bot = FeishuBot(
    webhook_url="https://open.feishu.cn/open-apis/bot/v2/hook/...",
    app_id="cli_...",
    app_secret="...",
)

# 文字消息
bot.send_text("标题", "内容")

# 图片 + 文字
bot.send_image_with_text("/path/to/qrcode.png", "请扫码", "说明文字")
```

### 测试

```bash
python tests/test_feishu.py
python tests/test_feishu.py /path/to/image.png
```

## 扩展其他机器人

未来可以在 `im_bots/` 目录下新增模块，例如：

- `im_bots/wechat.py`：微信机器人
- `im_bots/dingtalk.py`：钉钉机器人
- `im_bots/wecom.py`：企业微信机器人

然后在 `im_bots/__init__.py` 中导出即可。
