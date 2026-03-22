"""
Tests for digest Excel generation and email attachment logic.
Covers the two bugs fixed:
1. Excel not attached when 0 tenders (empty list is falsy)
2. Tender data missing fields → empty columns in Excel
"""

import io
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from openpyxl import load_workbook

from app.services.email_service import generate_tender_excel, send_notification_email
from app.services.digest_service import _cell_scalar


# ---------------------------------------------------------------------------
# _cell_scalar helper
# ---------------------------------------------------------------------------

def test_cell_scalar_string():
    assert _cell_scalar("hello") == "hello"


def test_cell_scalar_dict_eng():
    assert _cell_scalar({"eng": "English title", "deu": "Deutscher Titel"}) == "English title"


def test_cell_scalar_dict_value_key():
    assert _cell_scalar({"value": "Some value"}) == "Some value"


def test_cell_scalar_dict_fallback():
    assert _cell_scalar({"fra": "Titre français"}) == "Titre français"


def test_cell_scalar_dict_empty():
    assert _cell_scalar({}) == ""


def test_cell_scalar_list():
    assert _cell_scalar(["ES", "DE", "FR"]) == "ES, DE, FR"


def test_cell_scalar_list_with_none():
    assert _cell_scalar(["ES", None, "FR"]) == "ES, FR"


def test_cell_scalar_none():
    assert _cell_scalar(None) is None


def test_cell_scalar_number():
    assert _cell_scalar(42) == 42


# ---------------------------------------------------------------------------
# generate_tender_excel
# ---------------------------------------------------------------------------

EXPECTED_HEADERS = [
    "Notice ID", "Tender Title", "Buyer", "Buyer Country",
    "Performance Country", "Publication Date", "Submission Deadline",
    "Description", "Budget", "Currency", "Form Type", "HTML Link", "PDF Link"
]


def _load_excel(excel_bytes: bytes):
    return load_workbook(io.BytesIO(excel_bytes))


def test_excel_empty_tenders_has_headers():
    """Bug #1: Excel must be valid even with 0 tenders."""
    data = generate_tender_excel([], "test_filter")
    wb = _load_excel(data)
    ws = wb.active
    headers = [ws.cell(row=1, column=c).value for c in range(1, 14)]
    assert headers == EXPECTED_HEADERS
    assert ws.max_row == 1  # only header row


def test_excel_single_tender_all_fields():
    """Bug #2: All 13 columns must be populated when data is provided."""
    tender = {
        "notice_id": "123456-2026",
        "title": "Road construction",
        "buyer_name": "City of Madrid",
        "buyer_country": "ESP",
        "performance_country": "ESP",
        "publication_date": "2026-03-21",
        "deadline": "2026-04-15",
        "description": "Construction of highway segment",
        "estimated_value": 500000.0,
        "currency": "EUR",
        "form_type": "Contract notice",
        "html_url": "https://ted.europa.eu/notice/123456-2026",
        "pdf_url": "https://ted.europa.eu/notice/123456-2026.pdf",
    }
    data = generate_tender_excel([tender], "test_filter")
    wb = _load_excel(data)
    ws = wb.active
    assert ws.max_row == 2  # header + 1 data row
    row_values = [ws.cell(row=2, column=c).value for c in range(1, 14)]
    # No cell should be None or empty for this complete tender
    for i, val in enumerate(row_values):
        assert val is not None and val != "", f"Column {EXPECTED_HEADERS[i]} (index {i}) is empty"


def test_excel_partial_tender_no_crash():
    """Tender with only minimal fields should not crash."""
    tender = {
        "notice_id": "999-2026",
        "title": "Test tender",
    }
    data = generate_tender_excel([tender], "test_filter")
    wb = _load_excel(data)
    ws = wb.active
    assert ws.max_row == 2
    assert ws.cell(row=2, column=1).value == "999-2026"
    assert ws.cell(row=2, column=2).value == "Test tender"


def test_excel_multiple_tenders():
    tenders = [
        {"notice_id": f"ID-{i}", "title": f"Tender {i}"} for i in range(5)
    ]
    data = generate_tender_excel(tenders, "bulk")
    wb = _load_excel(data)
    ws = wb.active
    assert ws.max_row == 6  # header + 5 rows


def test_excel_dict_field_values():
    """Multilingual dict fields should be resolved to a string."""
    tender = {
        "notice_id": "ML-001",
        "title": {"eng": "English title", "deu": "Deutscher Titel"},
        "buyer_name": {"eng": "Buyer EN"},
    }
    data = generate_tender_excel([tender], "ml_test")
    wb = _load_excel(data)
    ws = wb.active
    title_val = ws.cell(row=2, column=2).value
    assert title_val is not None
    assert "English" in str(title_val) or "Deutscher" in str(title_val)


# ---------------------------------------------------------------------------
# send_notification_email — attachment logic
# ---------------------------------------------------------------------------

def test_email_attaches_excel_with_empty_tenders():
    """Bug #1 regression: Excel must be attached even when tenders=[]."""
    with patch("app.services.email_service.get_email_settings") as mock_settings, \
         patch("app.services.email_service.aiosmtplib") as mock_smtp:
        mock_settings.return_value = {
            "smtp_server": "smtp.test.com",
            "smtp_port": 587,
            "smtp_username": "user@test.com",
            "smtp_password": "pass",
            "from_email": "from@test.com",
            "from_name": "Test"
        }
        mock_smtp.send = AsyncMock(return_value=None)

        result = asyncio.run(send_notification_email(
            to_email="to@test.com",
            subscription_name="test_sub",
            tenders=[],
            attach_pdf=True,
            filter_info={"countries": ["ESP"]}
        ))

        assert result is True
        # Verify that send was called
        mock_smtp.send.assert_called_once()
        # Get the message that was sent
        msg = mock_smtp.send.call_args[0][0]
        # Check that there is an attachment (MIMEApplication part)
        payloads = msg.get_payload()
        has_excel = False
        for part in payloads:
            ct = part.get_content_type()
            if "spreadsheet" in ct or "application" in ct:
                has_excel = True
            # Also check nested parts
            if hasattr(part, 'get_payload') and isinstance(part.get_payload(), list):
                for sub in part.get_payload():
                    ct2 = sub.get_content_type()
                    if "spreadsheet" in ct2 or "application" in ct2:
                        has_excel = True
        assert has_excel, "Excel attachment not found in email"


def test_email_attaches_excel_with_tenders():
    """Excel should be attached when tenders are present."""
    with patch("app.services.email_service.get_email_settings") as mock_settings, \
         patch("app.services.email_service.aiosmtplib") as mock_smtp:
        mock_settings.return_value = {
            "smtp_server": "smtp.test.com",
            "smtp_port": 587,
            "smtp_username": "user@test.com",
            "smtp_password": "pass",
            "from_email": "from@test.com",
            "from_name": "Test"
        }
        mock_smtp.send = AsyncMock(return_value=None)

        tenders = [{"notice_id": "T-1", "title": "Test"}]
        result = asyncio.run(send_notification_email(
            to_email="to@test.com",
            subscription_name="test_sub",
            tenders=tenders,
            attach_pdf=True,
        ))

        assert result is True
        mock_smtp.send.assert_called_once()


def test_email_no_attachment_when_attach_pdf_false():
    """When attach_pdf=False, no Excel should be attached."""
    with patch("app.services.email_service.get_email_settings") as mock_settings, \
         patch("app.services.email_service.aiosmtplib") as mock_smtp:
        mock_settings.return_value = {
            "smtp_server": "smtp.test.com",
            "smtp_port": 587,
            "smtp_username": "user@test.com",
            "smtp_password": "pass",
            "from_email": "from@test.com",
            "from_name": "Test"
        }
        mock_smtp.send = AsyncMock(return_value=None)

        result = asyncio.run(send_notification_email(
            to_email="to@test.com",
            subscription_name="test_sub",
            tenders=[{"notice_id": "T-1", "title": "Test"}],
            attach_pdf=False,
        ))

        assert result is True
        msg = mock_smtp.send.call_args[0][0]
        payloads = msg.get_payload()
        for part in payloads:
            ct = part.get_content_type()
            assert "spreadsheet" not in ct, "Excel should not be attached when attach_pdf=False"


# ---------------------------------------------------------------------------
# Digest tender data completeness
# ---------------------------------------------------------------------------

def test_digest_tender_mapping_all_fields():
    """Simulate a TED API notice and verify all fields are mapped."""
    raw_notice = {
        "publication-number": "2026/S 055-123456",
        "ND": "123456-2026",
        "notice-title": {"eng": "Highway Construction"},
        "buyer-name": {"eng": "Ministry of Transport"},
        "organisation-country-buyer": ["ESP"],
        "place-of-performance-country-lot": ["ESP", "PRT"],
        "PD": "2026-03-21",
        "deadline-receipt-tender-date-lot": ["2026-04-30T23:59:00+02:00"],
        "description-lot": {"eng": "Construction of 50km highway segment"},
        "BT-27-Procedure": 2500000,
        "BT-27-Lot-Currency": "EUR",
        "form-type": "competition",
        "notice-url": "https://ted.europa.eu/notice/123456-2026",
        "links": {
            "html": {"ENG": "https://ted.europa.eu/en/notice/123456-2026"},
            "pdf": {"ENG": "https://ted.europa.eu/en/notice/123456-2026.pdf"},
        },
    }

    # Replicate the mapping logic from digest_service
    n = raw_notice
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

    tender = {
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
    }

    assert tender['notice_id'] == "2026/S 055-123456"
    assert tender['title'] == "English title" or "Highway" in str(tender['title'])
    assert tender['buyer_country'] == "ESP"
    assert tender['performance_country'] == "ESP, PRT"
    assert tender['publication_date'] == "2026-03-21"
    assert "2026-04-30" in str(tender['deadline'])
    assert tender['estimated_value'] == 2500000
    assert tender['currency'] == "EUR"
    assert tender['form_type'] == "competition"
    assert "123456-2026" in tender['html_url']
    assert tender['pdf_url'].endswith(".pdf")

    # Now generate Excel and verify it's not empty
    excel_bytes = generate_tender_excel([tender], "full_test")
    wb = _load_excel(excel_bytes)
    ws = wb.active
    row_values = [ws.cell(row=2, column=c).value for c in range(1, 14)]
    non_empty = [v for v in row_values if v is not None and v != "" and v != 0]
    assert len(non_empty) >= 10, f"Expected at least 10 non-empty columns, got {len(non_empty)}: {row_values}"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
