import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from parser.gst_extractor import (
    extract_gstin,
    extract_vendor_name,
    extract_invoice_number,
    extract_invoice_date,
    extract_total_amount,
    extract_taxes,
    compute_confidence,
    extract_all,
)


SAMPLE_INVOICE = """TAX INVOICE
ACME TRADING COMPANY PVT LTD
GSTIN: 29AABCU9603R1ZJ
INVOICE NO: INV/2024/001
INVOICE DATE: 15/01/2024

ITEM          QTY   RATE     AMOUNT
WIDGET A       10   100.00   1,000.00
WIDGET B        5   200.00   1,000.00

SUB TOTAL                    2,000.00
CGST @9%                       180.00
SGST @9%                       180.00
GRAND TOTAL                  2,360.00
"""


class TestExtractGSTIN:
    def test_valid_gstin_extracted(self):
        assert extract_gstin(SAMPLE_INVOICE) == "29AABCU9603R1ZJ"

    def test_no_gstin(self):
        assert extract_gstin("NO MATCHING PATTERN HERE") == ""

    def test_invalid_gstin_skipped(self):
        text = "GSTIN: 99XXXXX0000X0ZX\nGSTIN: 29AABCU9603R1ZJ"
        assert extract_gstin(text) == "29AABCU9603R1ZJ"


class TestExtractVendorName:
    def test_keyword_m_s(self):
        text = "M/S KUMAR ENTERPRISES\nGSTIN: 29AABCU9603R1ZJ"
        assert extract_vendor_name(text, "29AABCU9603R1ZJ") == "KUMAR ENTERPRISES"

    def test_line_above_gstin(self):
        text = "SOME COMPANY LTD\nGSTIN: 29AABCU9603R1ZJ\nADDRESS LINE"
        assert extract_vendor_name(text, "29AABCU9603R1ZJ") == "SOME COMPANY LTD"

    def test_skip_tax_invoice_header(self):
        text = "TAX INVOICE\nMY COMPANY\nGSTIN: 29AABCU9603R1ZJ"
        assert extract_vendor_name(text, "29AABCU9603R1ZJ") == "MY COMPANY"

    def test_sold_by_keyword(self):
        text = "SOLD BY: ABC TRADERS\nGSTIN: 29AABCU9603R1ZJ"
        assert extract_vendor_name(text, "29AABCU9603R1ZJ") == "ABC TRADERS"

    def test_no_gstin_fallback(self):
        text = "TAX INVOICE\nFIRST REAL LINE\nOTHER STUFF"
        assert extract_vendor_name(text, "") == "FIRST REAL LINE"


class TestExtractInvoiceNumber:
    def test_standard_format(self):
        assert extract_invoice_number(SAMPLE_INVOICE) == "INV/2024/001"

    def test_bill_no(self):
        text = "BILL NO: B-2024-100"
        assert extract_invoice_number(text) == "B-2024-100"

    def test_invoice_hash(self):
        text = "INVOICE # 123456"
        assert extract_invoice_number(text) == "123456"

    def test_no_match(self):
        assert extract_invoice_number("SOME RANDOM TEXT WITHOUT KEYWORDS") == ""

    def test_ref_no(self):
        text = "REF NO: REF/2024/005"
        assert extract_invoice_number(text) == "REF/2024/005"


class TestExtractInvoiceDate:
    def test_dd_mm_yyyy_slash(self):
        assert extract_invoice_date("INVOICE DATE: 15/01/2024") == "2024-01-15"

    def test_dd_mm_yyyy_dash(self):
        assert extract_invoice_date("BILL DATE: 20-03-2024") == "2024-03-20"

    def test_dd_mm_yyyy_dot(self):
        assert extract_invoice_date("DATE: 05.12.2023") == "2023-12-05"

    def test_dd_mon_yyyy(self):
        assert extract_invoice_date("INVOICE DATE: 15 JAN 2024") == "2024-01-15"

    def test_dd_mon_yy(self):
        assert extract_invoice_date("DATED: 15-JAN-24") == "2024-01-15"

    def test_iso_format(self):
        assert extract_invoice_date("DATE: 2024-01-15") == "2024-01-15"

    def test_fallback_no_keyword(self):
        assert extract_invoice_date("SOME TEXT 15/01/2024 MORE") == "2024-01-15"

    def test_no_date(self):
        assert extract_invoice_date("NO MATCHING PATTERN HERE") == ""

    def test_from_sample(self):
        assert extract_invoice_date(SAMPLE_INVOICE) == "2024-01-15"


class TestExtractTotalAmount:
    def test_grand_total(self):
        assert extract_total_amount(SAMPLE_INVOICE) == 2360.00

    def test_invoice_value(self):
        text = "INVOICE VALUE: RS. 15,000.50"
        assert extract_total_amount(text) == 15000.50

    def test_amount_payable(self):
        text = "AMOUNT PAYABLE: 5000.00"
        assert extract_total_amount(text) == 5000.00

    def test_total_with_commas(self):
        text = "GRAND TOTAL: 1,23,456.78"
        assert extract_total_amount(text) == 123456.78

    def test_no_total(self):
        assert extract_total_amount("NO TOTAL HERE") == 0.0

    def test_rupee_symbol(self):
        text = "GRAND TOTAL: ₹2,500.00"
        assert extract_total_amount(text) == 2500.00

    def test_total_line_rightmost_with_tax(self):
        """Amazon-style TOTAL line: tax then total, pick rightmost."""
        text = "TOTAL: ₹275.20 ₹1,804.05"
        assert extract_total_amount(text) == 1804.05

    def test_total_line_rightmost_no_space(self):
        """Amazon-style TOTAL line with no space between amounts."""
        text = "TOTAL: ₹275.20₹1,804.05"
        assert extract_total_amount(text) == 1804.05

    def test_year_candidate_rejected(self):
        """Year-like value 2025 must not be selected as total."""
        text = "ORDER DATE: 06.06.2025\nTOTAL: ₹123.42₹1,152.00"
        assert extract_total_amount(text) == 1152.00

    def test_year_only_candidate_rejected(self):
        """If only year-like candidates exist, return 0."""
        text = "DATE: 2025\nSOME TEXT"
        assert extract_total_amount(text) == 0.0

    def test_hsn_code_rejected(self):
        """8-digit HSN code must not be selected as total."""
        text = "HSN:33072000\nTOTAL: ₹57.66₹378.00"
        assert extract_total_amount(text) == 378.00

    def test_hsn_code_not_monetary(self):
        """8-digit number without formatting rejected even without HSN label."""
        text = "PRODUCT CODE 64039990\nTOTAL: ₹243.92₹1,599.00"
        assert extract_total_amount(text) == 1599.00

    def test_invoice_value_next_line(self):
        """INVOICE VALUE: on one line, amount on next line."""
        text = "INVOICE VALUE:\n1,599.00"
        assert extract_total_amount(text) == 1599.00

    def test_single_total_value(self):
        """Single TOTAL value without tax prefix."""
        text = "TOTAL: ₹999.00"
        assert extract_total_amount(text) == 999.00

    def test_payment_line_skipped(self):
        """Lines with PAYMENT/TRANSACTION metadata should be skipped by P1."""
        text = "PAYMENT TRANSACTION ID: DATE & TIME: 06/06/2025, 16:53:43 INVOICE VALUE: MODE OF PAYMENT: CREDIT\nTOTAL: ₹1,152.00"
        assert extract_total_amount(text) == 1152.00

    def test_multi_page_total_from_full_text(self):
        """First invoice TOTAL in header zone, second invoice TOTAL in footer zone."""
        full = "Tax Invoice\nTOTAL: ₹22.72₹149.00\nTax Invoice\nSGST @9%: 0.38\nTOTAL: ₹0.76 ₹5.00"
        footer = "SGST @9%: 0.38\nTOTAL: ₹0.76 ₹5.00"
        assert extract_total_amount(full, footer_text=footer) == 149.00


class TestExtractTaxes:
    def test_cgst_sgst(self):
        taxes = extract_taxes(SAMPLE_INVOICE)
        assert taxes["cgst"] == 180.00
        assert taxes["sgst"] == 180.00
        assert taxes["igst"] == 0.0

    def test_igst_only(self):
        text = "IGST @18%: 360.00"
        taxes = extract_taxes(text)
        assert taxes["igst"] == 360.00
        assert taxes["cgst"] == 0.0
        assert taxes["sgst"] == 0.0

    def test_no_tax(self):
        taxes = extract_taxes("NO TAX INFO")
        assert taxes == {"cgst": 0.0, "sgst": 0.0, "igst": 0.0}

    def test_utgst_as_sgst(self):
        text = "CGST @9%: 100.00\nUTGST @9%: 100.00"
        taxes = extract_taxes(text)
        assert taxes["sgst"] == 100.00
        assert taxes["igst"] == 0.0


class TestConfidenceScoring:
    def test_full_confidence(self):
        data = {
            "vendor_name": "ACME",
            "gstin": "29AABCU9603R1ZJ",
            "invoice_number": "INV-001",
            "invoice_date": "2024-01-15",
            "total_amount": 2360.00,
            "cgst": 180.00,
            "sgst": 180.00,
            "igst": 0.0,
        }
        assert compute_confidence(data) == 100

    def test_all_missing(self):
        data = {
            "vendor_name": "",
            "gstin": "",
            "invoice_number": "",
            "invoice_date": "",
            "total_amount": 0.0,
            "cgst": 0.0,
            "sgst": 0.0,
            "igst": 0.0,
        }
        assert compute_confidence(data) == 0

    def test_gstin_missing_only(self):
        data = {
            "vendor_name": "ACME",
            "gstin": "",
            "invoice_number": "INV-001",
            "invoice_date": "2024-01-15",
            "total_amount": 1000.00,
            "cgst": 90.00,
            "sgst": 90.00,
            "igst": 0.0,
        }
        assert compute_confidence(data) == 75

    def test_cgst_sgst_mismatch(self):
        data = {
            "vendor_name": "ACME",
            "gstin": "29AABCU9603R1ZJ",
            "invoice_number": "INV-001",
            "invoice_date": "2024-01-15",
            "total_amount": 1000.00,
            "cgst": 90.00,
            "sgst": 80.00,
            "igst": 0.0,
        }
        assert compute_confidence(data) == 95


class TestTotalAmountExcludeSubTotal:
    """Regression: P1 must skip lines matching _TOTAL_EXCLUDE_LINE_RE."""

    def test_sub_total_inr_skipped_in_p1(self):
        text = (
            "Sub Total INR 7869.00\n"
            "IGST @18% 1416.42\n"
            "Total INR 9285.42\n"
        )
        assert extract_total_amount(text) == 9285.42


class TestExtractAll:
    def test_full_extraction(self):
        result = extract_all(SAMPLE_INVOICE)
        assert result["gstin"] == "29AABCU9603R1ZJ"
        assert result["invoice_number"] == "INV/2024/001"
        assert result["invoice_date"] == "2024-01-15"
        assert result["total_amount"] == 2360.00
        assert result["cgst"] == 180.00
        assert result["sgst"] == 180.00
        assert result["igst"] == 0.0
        assert result["confidence_score"] == 100
        assert "_gstin_raw" not in result
        assert "_total_raw" not in result
