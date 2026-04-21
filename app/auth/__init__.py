"""Authentication module -- API Key inbound auth, Kingdee/DingTalk token managers."""

from app.auth.dingtalk import dingtalk_token_manager
from app.auth.kingdee import kingdee_token_manager

__all__ = [
    "dingtalk_token_manager",
    "kingdee_token_manager",
]
