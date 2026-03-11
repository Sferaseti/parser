"""
Telegram service for sending tender notifications
"""

import asyncio
import json
from typing import Dict, Any, List, Optional
import aiohttp

from ..database import SessionLocal
from ..models import TelegramSettings


def get_telegram_settings() -> Optional[Dict[str, Any]]:
    """Fetch active Telegram bot settings from DB"""
    db = SessionLocal()
    try:
        settings = db.query(TelegramSettings).filter(TelegramSettings.is_active == True).first()
        if not settings:
            return None
        return {
            "bot_username": settings.bot_username,
            "bot_token": settings.bot_token,
        }
    finally:
        db.close()


async def send_telegram_message(chat_ref: str, text: str) -> bool:
    """
    Send a message via Telegram Bot API.
    chat_ref: numeric chat_id or '@username' (requires user started the bot)
    """
    result = await send_telegram_message_detailed(chat_ref, text)
    return result.get("ok", False)


def normalize_chat_ref(chat_ref: str) -> str:
    value = (chat_ref or "").strip()
    if value.startswith("https://t.me/"):
        value = value.replace("https://t.me/", "").strip()
    if value.startswith("http://t.me/"):
        value = value.replace("http://t.me/", "").strip()
    value = value.strip("/")
    if not value:
        return ""
    if value.startswith("@"):
        return value
    if value.lstrip("-").isdigit():
        return value
    return f"@{value}"


async def _resolve_chat_id_by_username(token: str, username_ref: str) -> Optional[str]:
    normalized = normalize_chat_ref(username_ref)
    if not normalized.startswith("@"):
        return None
    username = normalized[1:].lower()
    api_url = f"https://api.telegram.org/bot{token}/getUpdates"
    async with aiohttp.ClientSession() as session:
        async with session.get(api_url, timeout=15) as resp:
            if resp.status != 200:
                return None
            try:
                data = await resp.json()
            except Exception:
                return None
            if not data.get("ok"):
                return None
            for update in reversed(data.get("result", [])):
                message = update.get("message") or update.get("edited_message") or {}
                from_user = message.get("from") or {}
                chat = message.get("chat") or {}
                chat_username = (chat.get("username") or "").lower()
                from_username = (from_user.get("username") or "").lower()
                if username in (chat_username, from_username):
                    chat_id = chat.get("id")
                    if chat_id is not None:
                        return str(chat_id)
            return None


async def send_telegram_message_detailed(chat_ref: str, text: str) -> Dict[str, Any]:
    cfg = get_telegram_settings()
    if not cfg:
        return {"ok": False, "error": "Telegram bot is not configured", "chat_ref": chat_ref}

    normalized_chat_ref = normalize_chat_ref(chat_ref)
    if not normalized_chat_ref:
        return {"ok": False, "error": "Telegram chat reference is empty", "chat_ref": chat_ref}

    token = cfg["bot_token"]
    api_url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": normalized_chat_ref,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(api_url, json=payload, timeout=15) as resp:
            if resp.status == 200:
                return {"ok": True, "chat_ref": normalized_chat_ref}
            try:
                data = await resp.json()
                description = data.get("description") or f"HTTP {resp.status}"
                print("Telegram send error:", data)
            except Exception:
                description = f"HTTP {resp.status}"
                print("Telegram send error status:", resp.status)

    if "chat not found" in description.lower() and normalized_chat_ref.startswith("@"):
        resolved_chat_id = await _resolve_chat_id_by_username(token, normalized_chat_ref)
        if resolved_chat_id:
            retry_payload = {
                "chat_id": resolved_chat_id,
                "text": text,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            }
            async with aiohttp.ClientSession() as session:
                async with session.post(api_url, json=retry_payload, timeout=15) as retry_resp:
                    if retry_resp.status == 200:
                        return {"ok": True, "chat_ref": resolved_chat_id}
                    try:
                        retry_data = await retry_resp.json()
                        retry_desc = retry_data.get("description") or f"HTTP {retry_resp.status}"
                    except Exception:
                        retry_desc = f"HTTP {retry_resp.status}"
                    return {"ok": False, "error": retry_desc, "chat_ref": normalized_chat_ref}

        bot_username = cfg.get("bot_username", "")
        bot_hint = f"https://t.me/{bot_username}" if bot_username else "your bot link"
        return {
            "ok": False,
            "error": f"{description}. Откройте {bot_hint}, нажмите Start и повторите проверку.",
            "chat_ref": normalized_chat_ref
        }

    return {"ok": False, "error": description, "chat_ref": normalized_chat_ref}


def _fmt_value(value: Any, default: str = "—") -> str:
    if value is None:
        return default
    if isinstance(value, list):
        cleaned = [str(v).strip() for v in value if v is not None and str(v).strip()]
        return ", ".join(cleaned) if cleaned else default
    text = str(value).strip()
    return text if text else default


def format_tender_message(
    subscription_name: str,
    tenders: List[Dict[str, Any]],
    lang: str = "ru",
    filter_info: Optional[Dict[str, Any]] = None
) -> str:
    if lang not in ("ru", "en"):
        lang = "ru"
    info = filter_info or {}
    found = len(tenders)
    min_value = info.get("min_value")
    max_value = info.get("max_value")
    budget = "—"
    if min_value is not None or max_value is not None:
        budget = f"{min_value if min_value is not None else 0} .. {max_value if max_value is not None else '∞'}"
    date_from = _fmt_value(info.get("date_from"), "")
    date_to = _fmt_value(info.get("date_to"), "")
    date_range = "—"
    if date_from or date_to:
        date_range = f"{date_from or '...'} → {date_to or '...'}"
    schedule = f"{_fmt_value(info.get('delivery_time'))} ({_fmt_value(info.get('delivery_timezone'))})"

    if lang == "ru":
        return (
            f"<b>TED Tender Monitor</b>\n"
            f"Фильтр: <b>{subscription_name}</b>\n"
            f"Найдено тендеров: <b>{found}</b>\n\n"
            f"Структура фильтра:\n"
            f"• Страны: {_fmt_value(info.get('countries'))}\n"
            f"• CPV: {_fmt_value(info.get('cpv_codes'))}\n"
            f"• Ключевые слова: {_fmt_value(info.get('keywords'))}\n"
            f"• Исключить: {_fmt_value(info.get('exclude_keywords'))}\n"
            f"• Бюджет: {budget}\n"
            f"• Даты: {date_range}\n"
            f"• Расписание: {schedule}\n\n"
            f"Полный список тендеров во вложенном Excel."
        )
    return (
        f"<b>TED Tender Monitor</b>\n"
        f"Filter: <b>{subscription_name}</b>\n"
        f"Found tenders: <b>{found}</b>\n\n"
        f"Filter structure:\n"
        f"• Countries: {_fmt_value(info.get('countries'))}\n"
        f"• CPV: {_fmt_value(info.get('cpv_codes'))}\n"
        f"• Keywords: {_fmt_value(info.get('keywords'))}\n"
        f"• Exclude: {_fmt_value(info.get('exclude_keywords'))}\n"
        f"• Budget: {budget}\n"
        f"• Date range: {date_range}\n"
        f"• Schedule: {schedule}\n\n"
        f"Full tender list is attached in Excel."
    )


async def set_webhook(webhook_url: str) -> bool:
    """Optional: set Telegram webhook to receive updates at webhook_url"""
    cfg = get_telegram_settings()
    if not cfg:
        return False
    token = cfg["bot_token"]
    api_url = f"https://api.telegram.org/bot{token}/setWebhook"
    async with aiohttp.ClientSession() as session:
        async with session.post(api_url, json={"url": webhook_url}, timeout=15) as resp:
            return resp.status == 200


async def validate_telegram_bot_token(bot_token: str) -> Dict[str, Any]:
    token = (bot_token or "").strip()
    if not token:
        return {"ok": False, "error": "Telegram bot token is empty"}
    api_url = f"https://api.telegram.org/bot{token}/getMe"
    async with aiohttp.ClientSession() as session:
        async with session.get(api_url, timeout=15) as resp:
            try:
                data = await resp.json()
            except Exception:
                data = {}
            if resp.status == 200 and data.get("ok"):
                result = data.get("result") or {}
                return {
                    "ok": True,
                    "username": result.get("username"),
                    "bot_id": result.get("id")
                }
            description = data.get("description") if isinstance(data, dict) else None
            return {"ok": False, "error": description or f"HTTP {resp.status}"}


async def send_telegram_document(chat_ref: str, file_bytes: bytes, filename: str, caption: str = "") -> bool:
    result = await send_telegram_document_detailed(chat_ref, file_bytes, filename, caption)
    return result.get("ok", False)


async def send_telegram_document_detailed(chat_ref: str, file_bytes: bytes, filename: str, caption: str = "") -> Dict[str, Any]:
    """
    Send a document (e.g., Excel) to a Telegram user/channel.
    chat_ref: numeric chat_id or '@username'
    """
    cfg = get_telegram_settings()
    if not cfg:
        return {"ok": False, "error": "Telegram bot is not configured", "chat_ref": chat_ref}
    normalized_chat_ref = normalize_chat_ref(chat_ref)
    if not normalized_chat_ref:
        return {"ok": False, "error": "Telegram chat reference is empty", "chat_ref": chat_ref}
    token = cfg["bot_token"]
    url = f"https://api.telegram.org/bot{token}/sendDocument"

    data = aiohttp.FormData()
    data.add_field('chat_id', normalized_chat_ref)
    data.add_field('document', file_bytes, filename=filename, content_type='application/octet-stream')
    if caption:
        data.add_field('caption', caption)

    async with aiohttp.ClientSession() as session:
        async with session.post(url, data=data, timeout=30) as resp:
            if resp.status == 200:
                return {"ok": True, "chat_ref": normalized_chat_ref}
            try:
                err = await resp.json()
                print("Telegram sendDocument error:", err)
                description = err.get("description") or f"HTTP {resp.status}"
            except Exception:
                print("Telegram sendDocument status:", resp.status)
                description = f"HTTP {resp.status}"

    if "chat not found" in description.lower() and normalized_chat_ref.startswith("@"):
        resolved_chat_id = await _resolve_chat_id_by_username(token, normalized_chat_ref)
        if resolved_chat_id:
            retry_data = aiohttp.FormData()
            retry_data.add_field('chat_id', resolved_chat_id)
            retry_data.add_field('document', file_bytes, filename=filename, content_type='application/octet-stream')
            if caption:
                retry_data.add_field('caption', caption)
            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=retry_data, timeout=30) as retry_resp:
                    if retry_resp.status == 200:
                        return {"ok": True, "chat_ref": resolved_chat_id}
                    try:
                        retry_err = await retry_resp.json()
                        retry_desc = retry_err.get("description") or f"HTTP {retry_resp.status}"
                    except Exception:
                        retry_desc = f"HTTP {retry_resp.status}"
                    return {"ok": False, "error": retry_desc, "chat_ref": normalized_chat_ref}

    return {"ok": False, "error": description, "chat_ref": normalized_chat_ref}
