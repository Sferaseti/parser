from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

import logging

from .tender_monitor import TenderMonitorService
from ..models import Subscription, User, UserPreferences
from .email_service import send_notification_email, generate_tender_excel
from .telegram_service import send_telegram_message_detailed, send_telegram_document, format_tender_message

logger = logging.getLogger(__name__)


def _cell_scalar(value: Any) -> Any:
    if isinstance(value, dict):
        for key in ("eng", "en", "deu", "de", "value"):
            if key in value and value[key]:
                return str(value[key])
        for v in value.values():
            if v:
                return str(v)
        return ""
    if isinstance(value, list):
        return ", ".join(str(v) for v in value if v)
    return value


def _generate_excel(tenders: List[Dict[str, Any]]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "TED Tenders"

    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    border_side = Side(style='thin', color="000000")
    border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)

    headers = ["Notice ID","Tender Title","Buyer","Buyer Country","Performance Country","Publication Date","Submission Deadline","Description","Budget","Currency","Form Type","HTML Link","PDF Link"]
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment
        cell.border = border

    column_widths = [20, 50, 30, 15, 15, 15, 15, 60, 15, 10, 15, 50, 50]
    for col_num, width in enumerate(column_widths, 1):
        ws.column_dimensions[get_column_letter(col_num)].width = width

    for row_num, t in enumerate(tenders, 2):
        data = [
            t.get('notice_id') or t.get('publication-number') or t.get('ND'),
            t.get('title') or t.get('notice-title') or '',
            t.get('buyer_name') or t.get('buyer-name') or '',
            t.get('buyer_country') or '',
            t.get('performance_country') or '',
            t.get('publication_date') or t.get('PD') or '',
            t.get('deadline') or '',
            (t.get('description') or '')[:500],
            t.get('estimated_value') or '',
            t.get('currency') or '',
            t.get('form_type') or t.get('form-type') or '',
            t.get('html_url') or '',
            t.get('pdf_url') or '',
        ]
        for col_num, value in enumerate(data, 1):
            cell = ws.cell(row=row_num, column=col_num)
            cell.value = _cell_scalar(value)
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if col_num == 9 and isinstance(value, (int, float)):
                cell.number_format = '#,##0.00'

    ws.freeze_panes = "A2"
    import io
    bio = io.BytesIO()
    wb.save(bio)
    bio.seek(0)
    return bio.read()


def _now_in_tz(tz_name: Optional[str]) -> datetime:
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo(tz_name)) if tz_name else datetime.utcnow()
    except Exception:
        return datetime.utcnow()


async def run_digest_once(db: Session):
    """Check subscriptions with delivery_time and send digest if time matches and not sent today"""
    subs = db.query(Subscription).filter(
        Subscription.is_active == True,
        (Subscription.notify_email == True) | (Subscription.notify_telegram == True)
    ).all()

    for sub in subs:
        try:
            delivery_timezone = (sub.delivery_timezone or "").strip() or "UTC"
            delivery_time = (sub.delivery_time or "").strip() or "12:00"
            now_local = _now_in_tz(delivery_timezone)
            hhmm_now = now_local.strftime('%H:%M')
            today_str = now_local.strftime('%Y-%m-%d')
            if sub.last_digest_date == today_str:
                continue
            if delivery_time != hhmm_now:
                continue

            # Build tenders using monitor service config
            monitor = TenderMonitorService(db)
            config = monitor._build_parser_config(sub)  # reuse
            # Daily digest policy:
            # - ignore user-selected subscription date range
            # - always use yesterday only
            yesterday = (now_local - timedelta(days=1)).strftime('%Y-%m-%d')
            config_filters = config.setdefault('filters', {})
            config_filters['date_from'] = {'value': yesterday}
            config_filters['date_to'] = {'value': yesterday}
            from ted_parser import TEDParser  # type: ignore
            parser = TEDParser(config_dict=config)
            notices: List[Dict[str, Any]] = []
            for page in range(1, 4):
                page_data = parser.search_notices(page=page, limit=100) or {}
                page_notices = page_data.get('notices', []) or []
                notices.extend(page_notices)
                if len(page_notices) < 100:
                    break
            notices = notices[:300]

            # format tenders list with all fields for excel and email body
            tenders = []
            for n in notices:
                links = n.get('links', {})
                html_links = links.get('html', {}) if isinstance(links, dict) else {}
                pdf_links = links.get('pdf', {}) if isinstance(links, dict) else {}
                html_url = ''
                pdf_url = ''
                for lang in ('ENG', 'DEU', 'FRA', 'SPA', 'ITA', 'POL', 'RUS'):
                    if not html_url and isinstance(html_links, dict) and html_links.get(lang):
                        html_url = str(html_links[lang])
                    if not pdf_url and isinstance(pdf_links, dict) and pdf_links.get(lang):
                        pdf_url = str(pdf_links[lang])
                buyer_country_raw = n.get('organisation-country-buyer', '')
                if isinstance(buyer_country_raw, list):
                    buyer_country = buyer_country_raw[0] if buyer_country_raw else ''
                else:
                    buyer_country = buyer_country_raw or ''
                perf_country_raw = n.get('place-of-performance-country-lot', '')
                if isinstance(perf_country_raw, list):
                    performance_country = ', '.join(str(c) for c in perf_country_raw if c)
                else:
                    performance_country = str(perf_country_raw) if perf_country_raw else ''
                deadline_raw = n.get('deadline-receipt-tender-date-lot', '')
                if isinstance(deadline_raw, list):
                    deadline_raw = deadline_raw[0] if deadline_raw else ''
                tenders.append({
                    'notice_id': n.get('publication-number', n.get('ND', '')),
                    'title': _cell_scalar(n.get('notice-title', '')),
                    'buyer_name': _cell_scalar(n.get('buyer-name', '')),
                    'buyer_country': buyer_country,
                    'performance_country': performance_country,
                    'publication_date': n.get('PD', ''),
                    'deadline': _cell_scalar(deadline_raw),
                    'description': _cell_scalar(n.get('description-lot', n.get('description-proc', ''))),
                    'estimated_value': n.get('BT-27-Procedure', n.get('BT-27-Lot', '')),
                    'currency': n.get('BT-27-Lot-Currency', n.get('NC', '')),
                    'form_type': n.get('form-type', n.get('TY', '')),
                    'html_url': html_url or n.get('notice-url', ''),
                    'pdf_url': pdf_url,
                    'links': links,
                })

            # Generate Excel attachment
            excel_bytes = generate_tender_excel(tenders, sub.name)
            filename = f"TED_Tenders_{yesterday}.xlsx"

            # Resolve subscription-level delivery with UserPreferences fallback
            user = db.query(User).filter(User.id == sub.user_id).first()
            prefs = db.query(UserPreferences).filter(UserPreferences.user_id == sub.user_id).first()
            use_email = bool(sub.notify_email)
            use_tg = bool(sub.notify_telegram)
            to_email = sub.notification_email or (prefs.notification_email if prefs and prefs.notification_email else None) or (user.email if user else None)
            chat_ref = sub.telegram_chat_id or sub.telegram_username or (prefs.telegram_username if prefs else None)
            filter_info = {
                "countries": sub.countries or [],
                "cpv_codes": sub.cpv_codes or [],
                "keywords": sub.keywords or [],
                "exclude_keywords": sub.exclude_keywords or [],
                "min_value": sub.min_value,
                "max_value": sub.max_value,
                "date_from": yesterday,
                "date_to": yesterday,
                "selection_date": yesterday,
                "delivery_time": delivery_time,
                "delivery_timezone": delivery_timezone,
            }

            # Send email with PDF body and Excel attached
            email_ok = None
            telegram_ok = None
            attempted_results: List[bool] = []
            if use_email and to_email:
                # Reuse existing email function (PDF body) and attach Excel by sending telegram? Minimal: send email with PDF only
                # Here we'll attach PDF via existing path and send Excel via Telegram if enabled, or extend later.
                email_ok = await send_notification_email(
                    to_email=to_email,
                    subscription_name=sub.name,
                    tenders=tenders,
                    attach_pdf=True,
                    filter_info=filter_info
                )
                attempted_results.append(bool(email_ok))

            logger.info(f"Digest sub={sub.id} ({sub.name}): {len(tenders)} tenders for {yesterday}, email={use_email}, tg={use_tg}, chat_ref={chat_ref}")

            telegram_text_ok = None
            if use_tg and chat_ref:
                text = format_tender_message(sub.name, tenders, "ru", filter_info=filter_info)
                text_result = await send_telegram_message_detailed(chat_ref, text)
                telegram_text_ok = text_result.get("ok")
                if telegram_text_ok:
                    chat_ref = text_result.get("chat_ref", chat_ref)
                telegram_ok = await send_telegram_document(chat_ref, excel_bytes, filename, caption=f"{sub.name} | {yesterday}")
                attempted_results.append(bool(telegram_text_ok))
                attempted_results.append(bool(telegram_ok))

            if attempted_results and not any(attempted_results):
                continue

            # Mark sent
            if not sub.delivery_time:
                sub.delivery_time = "12:00"
            if not sub.delivery_timezone:
                sub.delivery_timezone = "UTC"
            sub.last_digest_date = today_str
            db.add(sub)
            db.commit()
        except Exception as e:
            logger.error(f"Digest error for subscription {sub.id} ({sub.name}): {e}", exc_info=True)
            db.rollback()
            continue
