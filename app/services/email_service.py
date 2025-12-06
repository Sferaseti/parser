"""
Email service for sending tender notifications with PDF attachments
"""

import os
import io
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.application import MIMEApplication
from datetime import datetime
from typing import List, Dict, Any, Optional
import aiosmtplib
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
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


def generate_tender_pdf(tenders: List[Dict[str, Any]], subscription_name: str) -> bytes:
    """
    Generate a PDF document with tender information

    Args:
        tenders: List of tender dictionaries
        subscription_name: Name of the subscription filter

    Returns:
        bytes: PDF file content
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    # Title
    title = Paragraph(
        f"<b>Tender Notification: {subscription_name}</b>",
        styles['Title']
    )
    story.append(title)
    story.append(Spacer(1, 0.25*inch))

    # Date generated
    date_text = Paragraph(
        f"<i>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</i>",
        styles['Normal']
    )
    story.append(date_text)
    story.append(Spacer(1, 0.5*inch))

    # Summary
    summary = Paragraph(
        f"<b>Found {len(tenders)} matching tender(s)</b>",
        styles['Heading2']
    )
    story.append(summary)
    story.append(Spacer(1, 0.25*inch))

    # Each tender
    for idx, tender in enumerate(tenders, 1):
        # Tender header
        tender_title = Paragraph(
            f"<b>{idx}. {tender.get('title', 'N/A')}</b>",
            styles['Heading3']
        )
        story.append(tender_title)
        story.append(Spacer(1, 0.1*inch))

        # Tender details table
        data = [
            ['Notice ID:', tender.get('notice_id', 'N/A')],
            ['Country:', tender.get('country', 'N/A')],
            ['Value:', f"€{tender.get('value', 0):,.2f}" if tender.get('value') else 'N/A'],
            ['Deadline:', tender.get('deadline', 'N/A')],
            ['Publication Date:', tender.get('publication_date', 'N/A')],
            ['CPV Codes:', ', '.join(tender.get('cpv_codes', []))[:100]],
        ]

        table = Table(data, colWidths=[2*inch, 4*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.lightgrey),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.black),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        story.append(table)

        # Description
        if tender.get('description'):
            story.append(Spacer(1, 0.1*inch))
            desc_text = Paragraph(
                f"<b>Description:</b><br/>{tender.get('description', '')[:500]}...",
                styles['Normal']
            )
            story.append(desc_text)

        # Link
        if tender.get('url'):
            story.append(Spacer(1, 0.05*inch))
            link = Paragraph(
                f'<b>Link:</b> <link href="{tender.get("url")}">{tender.get("url")}</link>',
                styles['Normal']
            )
            story.append(link)

        story.append(Spacer(1, 0.3*inch))

    # Build PDF
    doc.build(story)
    pdf_content = buffer.getvalue()
    buffer.close()

    return pdf_content


async def send_notification_email(
    to_email: str,
    subscription_name: str,
    tenders: List[Dict[str, Any]],
    attach_pdf: bool = True
) -> bool:
    """
    Send email notification with tender information

    Args:
        to_email: Recipient email address
        subscription_name: Name of the subscription
        tenders: List of matching tenders
        attach_pdf: Whether to attach PDF (default: True)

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
        message = MIMEMultipart()
        message['Subject'] = f'TED Monitor: New Tenders for "{subscription_name}"'
        message['From'] = f"{from_name} <{from_email}>"
        message['To'] = to_email

        # Email body
        tender_count = len(tenders)
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif;">
                <h2 style="color: #2c3e50;">New Tender Notification</h2>
                <p>Hello,</p>
                <p>We found <strong>{tender_count}</strong> new tender(s) matching your subscription "<strong>{subscription_name}</strong>".</p>

                <h3>Tender Summary:</h3>
                <ul>
        """

        for tender in tenders[:5]:  # Show first 5 in email body
            body += f"""
                <li>
                    <strong>{tender.get('title', 'N/A')}</strong><br/>
                    Country: {tender.get('country', 'N/A')} |
                    Value: €{tender.get('value', 0):,.2f} |
                    Deadline: {tender.get('deadline', 'N/A')}<br/>
                    <a href="{tender.get('url', '#')}">View Details</a>
                </li>
            """

        if tender_count > 5:
            body += f"<li><em>... and {tender_count - 5} more (see attached PDF)</em></li>"

        body += """
                </ul>
                <p>Please find the complete details in the attached PDF document.</p>
                <hr style="border: 1px solid #eee;"/>
                <p style="color: #7f8c8d; font-size: 12px;">
                    TED Tender Monitor - European Public Procurement Monitoring<br/>
                    To manage your subscriptions, please log in to your account.
                </p>
            </body>
        </html>
        """

        message.attach(MIMEText(body, 'html'))

        # Attach PDF if requested
        if attach_pdf and tenders:
            pdf_content = generate_tender_pdf(tenders, subscription_name)
            pdf_attachment = MIMEApplication(pdf_content, _subtype='pdf')
            pdf_filename = f"tenders_{subscription_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d')}.pdf"
            pdf_attachment.add_header('Content-Disposition', 'attachment', filename=pdf_filename)
            message.attach(pdf_attachment)

        # Send email
        if not smtp_user or not smtp_password:
            print("WARNING: SMTP credentials not configured. Email not sent.")
            print(f"Would send to: {to_email}")
            print(f"Subject: {message['Subject']}")
            return False

        await aiosmtplib.send(
            message,
            hostname=smtp_server,
            port=smtp_port,
            username=smtp_user,
            password=smtp_password,
            start_tls=True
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
            attach_pdf=True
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
