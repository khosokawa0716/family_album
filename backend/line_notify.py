import os
import logging
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

LINE_BROADCAST_URL = "https://api.line.me/v2/bot/message/broadcast"


def get_display_name(user_name: Optional[str], nickname: Optional[str]) -> str:
    """通知に表示する投稿者名を決定する。ニックネーム優先（frontendのgetDisplayNameと同じ方針）。"""
    if nickname and nickname.strip():
        return nickname
    return user_name or "不明"


def build_upload_notification_message(
    media_type: str,
    count: int,
    title: Optional[str],
    user_name: Optional[str],
    nickname: Optional[str],
) -> str:
    """写真・動画アップロード時のLINE通知メッセージを組み立てる。

    media_type: "photo" または "video"
    count: 同時投稿された枚数（動画は常に1）
    """
    if media_type == "video":
        header = "新しい動画が投稿されました"
    elif count > 1:
        header = f"写真が{count}枚投稿されました"
    else:
        header = "新しい写真が投稿されました"

    lines = [header]

    if title and title.strip():
        lines.append(f"タイトル: {title.strip()}")

    lines.append(f"投稿者: {get_display_name(user_name, nickname)}")

    return "\n".join(lines)


def build_comment_notification_message(
    content: str,
    picture_title: Optional[str],
    user_name: Optional[str],
    nickname: Optional[str],
) -> str:
    """コメント投稿時のLINE通知メッセージを組み立てる。"""
    lines = ["新しいコメントが投稿されました"]

    if picture_title and picture_title.strip():
        lines.append(f"写真: {picture_title.strip()}")

    lines.append(f"投稿者: {get_display_name(user_name, nickname)}")
    lines.append(f"コメント: {content}")

    return "\n".join(lines)


async def send_line_broadcast(message: str) -> bool:
    """LINE公式アカウントの友だち全員にテキストメッセージをブロードキャスト送信する。

    LINE_CHANNEL_ACCESS_TOKEN未設定時は送信をスキップする。送信失敗時も例外は
    投げず、呼び出し元の処理（アップロード等）をブロックしないようにする。
    """
    token = os.getenv("LINE_CHANNEL_ACCESS_TOKEN")
    if not token:
        logger.info("LINE_CHANNEL_ACCESS_TOKEN is not set; skipping LINE notification")
        return False

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }
    payload = {"messages": [{"type": "text", "text": message}]}

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(LINE_BROADCAST_URL, headers=headers, json=payload)

        if response.status_code != 200:
            logger.error(f"LINE broadcast failed: status={response.status_code}, body={response.text}")
            return False

        return True

    except httpx.HTTPError as e:
        logger.error(f"LINE broadcast request failed: {e}")
        return False
