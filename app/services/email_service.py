"""
Email service for sending tender notifications with Excel attachments
"""

import os
import io
import re
import html
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from email.utils import formatdate, make_msgid
from datetime import datetime
from typing import List, Dict, Any, Optional
import aiosmtplib
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from ..database import SessionLocal
from ..models import EmailSettings


# Email configuration from environment variables (fallback)
SMTP_HOST = os.getenv('SMTP_HOST', 'smtp.gmail.com')
SMTP_PORT = int(os.getenv('SMTP_PORT', '587'))
SMTP_USER = os.getenv('SMTP_USER', '')
SMTP_PASSWORD = os.getenv('SMTP_PASSWORD', '')
FROM_EMAIL = os.getenv('FROM_EMAIL', SMTP_USER)


def get_email_settings() -> Optional[Dict[str, Any]]:
    """
    Get active email settings from database
    Returns dict with SMTP settings or None if not configured
    """
    db = SessionLocal()
    try:
        settings = db.query(EmailSettings).filter(EmailSettings.is_active == True).first()
        if settings:
            return {
                'smtp_server': settings.smtp_server,
                'smtp_port': settings.smtp_port,
                'smtp_username': settings.smtp_username,
                'smtp_password': settings.smtp_password,
                'from_email': settings.from_email,
                'from_name': settings.from_name or settings.from_email
            }
        return None
    finally:
        db.close()


def _first_non_empty(tender: Dict[str, Any], keys: List[str], default: Any = "") -> Any:
    for key in keys:
        value = tender.get(key)
        if value is None:
            continue
        if isinstance(value, str) and not value.strip():
            continue
        if isinstance(value, list) and len(value) == 0:
            continue
        return value
    return default


def _join_if_list(value: Any) -> str:
    if isinstance(value, list):
        return ", ".join([str(v) for v in value if v is not None and str(v).strip()])
    return str(value) if value is not None else ""


def _normalize_cell_value(value: Any) -> Any:
    if isinstance(value, dict):
        for key in ("eng", "en", "deu", "de"):
            v = value.get(key)
            if v is not None and str(v).strip():
                return str(v)
        for v in value.values():
            if v is not None and str(v).strip():
                return str(v)
        return ""
    if isinstance(value, list):
        return _join_if_list(value)
    return value


def _format_filter_value(value: Any, default: str = "—") -> str:
    if value is None:
        return default
    if isinstance(value, list):
        cleaned = [str(v).strip() for v in value if v is not None and str(v).strip()]
        return ", ".join(cleaned) if cleaned else default
    value_text = str(value).strip()
    return value_text if value_text else default


def _build_filter_rows(subscription_name: str, filter_info: Optional[Dict[str, Any]], tenders_count: int) -> List[tuple]:
    data = filter_info or {}
    min_value = data.get("min_value")
    max_value = data.get("max_value")
    budget_text = "—"
    if min_value is not None or max_value is not None:
        left = f"{min_value}" if min_value is not None else "0"
        right = f"{max_value}" if max_value is not None else "∞"
        budget_text = f"{left} .. {right}"
    date_from = _format_filter_value(data.get("date_from"), "")
    date_to = _format_filter_value(data.get("date_to"), "")
    date_range = "—"
    if date_from or date_to:
        date_range = f"{date_from or '...'} → {date_to or '...'}"
    schedule = f"{_format_filter_value(data.get('delivery_time'))} ({_format_filter_value(data.get('delivery_timezone'))})"
    selection_date = _format_filter_value(data.get("selection_date"))
    return [
        ("Filter name", _format_filter_value(subscription_name)),
        ("Selection date", selection_date),
        ("Found tenders", str(tenders_count)),
        ("Countries", _format_filter_value(data.get("countries"))),
        ("CPV codes", _format_filter_value(data.get("cpv_codes"))),
        ("Keywords", _format_filter_value(data.get("keywords"))),
        ("Exclude keywords", _format_filter_value(data.get("exclude_keywords"))),
        ("Budget range", budget_text),
        ("Date range", date_range),
        ("Delivery schedule", schedule),
    ]


def _get_multilingual_value(field_data: Any, priority_langs: List[str] = ['eng', 'deu', 'fra', 'spa', 'ita', 'pol', 'rus']) -> str:
    if not field_data:
        return ""
    if isinstance(field_data, dict):
        lowered = {str(k).lower(): v for k, v in field_data.items()}
        for lang in priority_langs:
            if lang in lowered:
                val = lowered[lang]
                if isinstance(val, list) and len(val) > 0:
                    return str(_normalize_cell_value(val[0]))
                return str(_normalize_cell_value(val))
        for val in field_data.values():
            if isinstance(val, list) and len(val) > 0:
                return str(_normalize_cell_value(val[0]))
            if val is not None and str(val).strip():
                return str(_normalize_cell_value(val))
        return ""
    if isinstance(field_data, list):
        if not field_data:
            return ""
        first = field_data[0]
        if isinstance(first, dict):
            if 'value' in first:
                return str(_normalize_cell_value(first.get('value')))
            for v in first.values():
                if v is not None and str(v).strip():
                    return str(_normalize_cell_value(v))
        return str(_normalize_cell_value(first))
    return str(_normalize_cell_value(field_data))


def _to_float(value: Any) -> Optional[float]:
    try:
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            s = value.replace(' ', '').replace('\u00a0', '')
            if ',' in s and s.count(',') == 1 and '.' not in s:
                s = s.replace(',', '.')
            s = re.sub(r'[^0-9\.\-]', '', s)
            return float(s) if s else None
        if isinstance(value, dict):
            for k in ('value', 'amount', 'val'):
                if k in value:
                    parsed = _to_float(value[k])
                    if parsed is not None:
                        return parsed
            for v in value.values():
                parsed = _to_float(v)
                if parsed is not None:
                    return parsed
            return None
        return None
    except Exception:
        return None


def _pick_link(links_map: Any, languages: List[str]) -> str:
    if not isinstance(links_map, dict):
        return ""
    for lang in languages:
        if lang in links_map and links_map[lang]:
            return str(links_map[lang])
        up = lang.upper()
        if up in links_map and links_map[up]:
            return str(links_map[up])
    for v in links_map.values():
        if v:
            return str(v)
    return ""


def _extract_tender_row(tender: Dict[str, Any]) -> List[Any]:
    notice_id = _first_non_empty(tender, ['notice_id', 'publication-number', 'ND'], '')
    title = _first_non_empty(tender, ['title', 'notice-title', 'TI'], '')
    buyer = _first_non_empty(tender, ['buyer_name', 'buyer-name', 'buyer'], '')
    buyer_country_raw = _first_non_empty(tender, ['buyer_country', 'organisation-country-buyer', 'country', 'CY'], '')
    performance_country_raw = _first_non_empty(tender, ['performance_country', 'place-of-performance-country-lot', 'place-of-performance', 'delivery_country'], '')
    publication_date = _first_non_empty(tender, ['publication_date', 'PD'], '')
    deadline = _first_non_empty(tender, ['deadline', 'submission_deadline', 'deadline-receipt-tender-date-lot', 'TD'], '')
    description = _first_non_empty(tender, ['description', 'description-lot', 'description-proc', 'summary', 'CONTENT'], '')
    budget = _first_non_empty(tender, ['estimated_value', 'value', 'BT-27-Procedure', 'BT-27-Lot'], '')
    currency = _first_non_empty(tender, ['currency', 'BT-27-Lot-Currency', 'NC', 'OC'], '')
    form_type = _first_non_empty(tender, ['form_type', 'form-type', 'TY'], '')
    html_url = _first_non_empty(tender, ['html_url', 'url', 'notice-url'], '')
    pdf_url = _first_non_empty(tender, ['pdf_url', 'pdf-link'], '')

    title = _get_multilingual_value(title)
    buyer = _get_multilingual_value(buyer)
    description = _get_multilingual_value(description)
    buyer_country = _join_if_list(_normalize_cell_value(buyer_country_raw))
    performance_country = _join_if_list(_normalize_cell_value(performance_country_raw))

    if isinstance(publication_date, str) and '+' in publication_date:
        publication_date = publication_date.split('+')[0]
    if isinstance(publication_date, str) and 'T' in publication_date:
        publication_date = publication_date.split('T')[0]

    if isinstance(deadline, list):
        deadline = deadline[0] if deadline else ''
    deadline = _normalize_cell_value(deadline)
    if isinstance(deadline, str) and '+' in deadline:
        deadline = deadline.split('+')[0]
    if isinstance(deadline, str) and 'T' in deadline:
        deadline = deadline.split('T')[0]

    budget_value: Any = budget
    if isinstance(budget, list):
        parsed = [v for v in (_to_float(item) for item in budget) if v is not None]
        budget_value = max(parsed) if parsed else ''
    else:
        parsed_one = _to_float(budget)
        budget_value = parsed_one if parsed_one is not None else _normalize_cell_value(budget)

    if isinstance(currency, list) and currency:
        currency = currency[0]
    if isinstance(currency, dict):
        currency = currency.get('value') or next(iter(currency.values()), '')

    links = tender.get('links', {})
    if isinstance(links, dict):
        if not html_url:
            html_url = _pick_link(links.get('html', {}), ['ENG', 'DEU', 'FRA', 'SPA', 'ITA', 'POL', 'RUS'])
        if not pdf_url:
            pdf_url = _pick_link(links.get('pdf', {}), ['ENG', 'DEU', 'FRA', 'SPA', 'ITA', 'POL', 'RUS'])

    return [
        _normalize_cell_value(notice_id),
        _normalize_cell_value(title),
        _normalize_cell_value(buyer),
        _normalize_cell_value(buyer_country),
        _normalize_cell_value(performance_country),
        _normalize_cell_value(publication_date),
        _normalize_cell_value(deadline),
        _normalize_cell_value(str(description)[:500] if description else ''),
        _normalize_cell_value(budget_value),
        _normalize_cell_value(currency),
        _normalize_cell_value(form_type),
        _normalize_cell_value(html_url),
        _normalize_cell_value(pdf_url)
    ]


def generate_tender_excel(tenders: List[Dict[str, Any]], subscription_name: str) -> bytes:
    """
    Generate an Excel document with tender information

    Args:
        tenders: List of tender dictionaries
        subscription_name: Name of the subscription filter

    Returns:
        bytes: Excel file content
    """
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Tenders"

    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    border_side = Side(style='thin', color="000000")
    border = Border(left=border_side, right=border_side, top=border_side, bottom=border_side)

    headers = [
        "Notice ID",
        "Tender Title",
        "Buyer",
        "Buyer Country",
        "Performance Country",
        "Publication Date",
        "Submission Deadline",
        "Description",
        "Budget",
        "Currency",
        "Form Type",
        "HTML Link",
        "PDF Link"
    ]
    for col_num, header in enumerate(headers, 1):
        cell = worksheet.cell(row=1, column=col_num)
        cell.value = header
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment
        cell.border = border

    column_widths = [20, 50, 30, 15, 15, 15, 15, 60, 15, 10, 15, 50, 50]
    for col_num, width in enumerate(column_widths, 1):
        worksheet.column_dimensions[get_column_letter(col_num)].width = width

    for row_num, tender in enumerate(tenders, 2):
        row_data = _extract_tender_row(tender)
        for col_num, value in enumerate(row_data, 1):
            cell = worksheet.cell(row=row_num, column=col_num)
            cell.value = value
            cell.border = border
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if col_num == 9 and isinstance(value, (int, float)):
                cell.number_format = '#,##0.00'
            if col_num in (12, 13) and isinstance(value, str) and value.startswith("http"):
                cell.hyperlink = value
                cell.style = "Hyperlink"

    worksheet.freeze_panes = "A2"

    buffer = io.BytesIO()
    workbook.save(buffer)
    excel_content = buffer.getvalue()
    buffer.close()

    return excel_content


async def send_notification_email(
    to_email: str,
    subscription_name: str,
    tenders: List[Dict[str, Any]],
    attach_pdf: bool = True,
    filter_info: Optional[Dict[str, Any]] = None
) -> bool:
    """
    Send email notification with tender information

    Args:
        to_email: Recipient email address
        subscription_name: Name of the subscription
        tenders: List of matching tenders
        attach_pdf: Whether to attach file (default: True)

    Returns:
        bool: True if sent successfully, False otherwise
    """
    try:
        # Get email settings from database or fallback to environment variables
        db_settings = get_email_settings()
        if db_settings:
            smtp_server = db_settings['smtp_server']
            smtp_port = db_settings['smtp_port']
            smtp_user = db_settings['smtp_username']
            smtp_password = db_settings['smtp_password']
            from_email = db_settings['from_email']
            from_name = db_settings['from_name']
        else:
            smtp_server = SMTP_HOST
            smtp_port = SMTP_PORT
            smtp_user = SMTP_USER
            smtp_password = SMTP_PASSWORD
            from_email = FROM_EMAIL
            from_name = FROM_EMAIL

        # Create message
        message = MIMEMultipart('mixed')
        message['Subject'] = f'TED Monitor: New Tenders for "{subscription_name}"'
        message['From'] = f"{from_name} <{from_email}>"
        message['To'] = to_email
        message['Date'] = formatdate(localtime=True)
        message['Message-ID'] = make_msgid(domain=from_email.split('@')[-1] if '@' in from_email else None)

        tender_count = len(tenders)
        filter_rows = _build_filter_rows(subscription_name, filter_info, tender_count)
        html_rows = "".join(
            f"<tr><td style='padding:8px 10px;border:1px solid #e5e7eb;background:#f8fafc;'><strong>{html.escape(label)}</strong></td>"
            f"<td style='padding:8px 10px;border:1px solid #e5e7eb;'>{html.escape(value)}</td></tr>"
            for label, value in filter_rows
        )
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color:#1f2937;">
                <h2 style="color: #1e3a8a; margin-bottom:8px;">TED Tender Monitor</h2>
                <p style="margin-top:0;">Filter report is ready. The full tender list is attached as an Excel file.</p>
                <table style="border-collapse:collapse; width:100%; max-width:760px; font-size:14px;">
                    {html_rows}
                </table>
                <p style="margin-top:14px;">Attachment: <strong>Excel with full tender list</strong></p>
            </body>
        </html>
        """
        text_rows = "\n".join([f"{label}: {value}" for label, value in filter_rows])
        text_body = f"TED Tender Monitor\n\n{text_rows}\n\nAttachment: Excel with full tender list"

        content_part = MIMEMultipart('alternative')
        content_part.attach(MIMEText(text_body, 'plain', 'utf-8'))
        content_part.attach(MIMEText(body, 'html', 'utf-8'))
        message.attach(content_part)

        # Attach Excel if requested (send even with 0 tenders — file will have headers)
        if attach_pdf:
            excel_content = generate_tender_excel(tenders, subscription_name)
            excel_attachment = MIMEApplication(
                excel_content,
                _subtype='vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            )
            safe_name = re.sub(r'[^a-zA-Z0-9_-]+', '_', subscription_name).strip('_')
            if not safe_name:
                safe_name = "subscription"
            excel_filename = f"tenders_{safe_name}_{datetime.now().strftime('%Y%m%d')}.xlsx"
            excel_attachment.add_header('Content-Disposition', 'attachment', filename=excel_filename)
            message.attach(excel_attachment)

        # Send email
        if not smtp_user or not smtp_password:
            print("WARNING: SMTP credentials not configured. Email not sent.")
            print(f"Would send to: {to_email}")
            print(f"Subject: {message['Subject']}")
            return False

        use_tls = int(smtp_port) == 465
        start_tls = int(smtp_port) != 465

        await aiosmtplib.send(
            message,
            hostname=smtp_server,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            use_tls=use_tls,
            start_tls=start_tls,
            timeout=30
        )

        print(f"✓ Email sent successfully to {to_email}")
        return True

    except Exception as e:
        print(f"ERROR sending email to {to_email}: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


async def send_bulk_notifications(
    subscriptions: List[Dict[str, Any]],
    tender_results: Dict[int, List[Dict[str, Any]]]
) -> Dict[str, Any]:
    """
    Send email notifications to multiple subscribers

    Args:
        subscriptions: List of subscription objects with user info
        tender_results: Dictionary mapping subscription_id to list of matching tenders

    Returns:
        dict: Summary of sent/failed emails
    """
    sent = 0
    failed = 0
    results = []

    for sub in subscriptions:
        subscription_id = sub.get('id')
        user_email = sub.get('user_email')
        subscription_name = sub.get('name')
        notify_email = sub.get('notify_email', True)

        if not notify_email or not user_email:
            continue

        tenders = tender_results.get(subscription_id, [])

        if not tenders:
            continue

        success = await send_notification_email(
            to_email=user_email,
            subscription_name=subscription_name,
            tenders=tenders,
            attach_pdf=True,
            filter_info=sub.get('filter_info')
        )

        if success:
            sent += 1
            results.append({
                'email': user_email,
                'subscription': subscription_name,
                'tender_count': len(tenders),
                'status': 'sent'
            })
        else:
            failed += 1
            results.append({
                'email': user_email,
                'subscription': subscription_name,
                'tender_count': len(tenders),
                'status': 'failed'
            })

    return {
        'total_sent': sent,
        'total_failed': failed,
        'results': results
    }
