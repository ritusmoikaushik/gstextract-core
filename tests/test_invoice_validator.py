"""Tests for the invoice validation gate.

Covers:
  - Hard gates (immediate rejection)
  - Soft signals (reject only if 2+ fail)
  - Acceptance of valid invoices
  - Edge cases
"""

import pytest
from validator.invoice_validator import validate_invoice


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _base_result(**overrides):
    """Return a valid extraction result with optional overrides."""
    result = {
        "vendor_name": "Test Corp",
        "gstin": "29AABCU9603R1ZJ",   # structurally valid, checksum valid
        "invoice_number": "INV-2026-001",
        "invoice_date": "2026-01-15",
        "total_amount": 11800.00,
        "cgst": 900.00,
        "sgst": 900.00,
        "igst": 0.0,
        "confidence_score": 80,
    }
    result.update(overrides)
    return result


_VALID_INVOICE_TEXT = """
TAX INVOICE
Seller: Test Corp
GSTIN: 29AABCU9603R1ZJ
Invoice No: INV-2026-001
Invoice Date: 15-01-2026
Item: Consulting Services
Amount: 10000.00
CGST @ 9%: 900.00
SGST @ 9%: 900.00
Total: 11800.00
"""


# ===========================================================================
# HARD GATE TESTS
# ===========================================================================

class TestHardGates:
    """Hard gates: any single failure causes rejection."""

    def test_total_amount_zero_rejected(self):
        result = _base_result(total_amount=0.0)
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert not is_valid
        assert "total_amount <= 0" in reason

    def test_total_amount_negative_rejected(self):
        result = _base_result(total_amount=-500.0)
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert not is_valid
        assert "total_amount <= 0" in reason

    def test_tax_exceeds_total_rejected(self):
        result = _base_result(total_amount=1000.0, cgst=600.0, sgst=600.0)
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert not is_valid
        assert "tax_sum" in reason

    def test_no_gstin_rejected(self):
        result = _base_result(gstin="")
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert not is_valid
        assert "GSTIN" in reason

    def test_invalid_gstin_format_rejected(self):
        result = _base_result(gstin="ABC123")
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert not is_valid
        assert "GSTIN" in reason

    def test_credit_note_rejected(self):
        text = _VALID_INVOICE_TEXT + "\nCREDIT NOTE"
        result = _base_result()
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "CREDIT NOTE" in reason

    def test_debit_note_rejected(self):
        text = _VALID_INVOICE_TEXT + "\nDEBIT NOTE"
        result = _base_result()
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "DEBIT NOTE" in reason

    def test_proforma_rejected(self):
        text = "PROFORMA INVOICE\n" + _VALID_INVOICE_TEXT
        result = _base_result()
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "PROFORMA" in reason

    def test_bank_statement_rejected(self):
        text = "BANK STATEMENT\nDate: 01-01-2026\nDebit: 5000\nCredit: 3000"
        result = _base_result()
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "BANK STATEMENT" in reason

    def test_salary_slip_rejected(self):
        text = "SALARY SLIP\nEmployee: John\nNet Payable: 50000"
        result = _base_result()
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "SALARY SLIP" in reason

    def test_total_looks_like_year_rejected(self):
        result = _base_result(total_amount=2026.0, cgst=0.0, sgst=0.0, igst=0.0)
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert not is_valid
        assert "year" in reason

    def test_total_2000_looks_like_year_rejected(self):
        result = _base_result(total_amount=2000.0, cgst=0.0, sgst=0.0, igst=0.0)
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert not is_valid
        assert "year" in reason

    def test_total_year_with_taxes_accepted(self):
        """Total of 2024 with taxes present is a real invoice, not a year."""
        result = _base_result(total_amount=2024.0, cgst=100.0, sgst=100.0, igst=0.0)
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid

    def test_minimum_2_of_3_fails(self):
        """Only GSTIN present (no invoice_number, total=0 caught earlier).
        Test with total > 0 but no invoice_number and no gstin."""
        result = _base_result(gstin="", invoice_number="", total_amount=5000.0)
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert not is_valid
        # Either "no valid GSTIN" (hard gate #3) or "2-of-3" — GSTIN gate fires first
        assert "GSTIN" in reason

    def test_minimum_2_of_3_only_total(self):
        """Valid GSTIN format but no invoice number — should still pass (2 of 3: GSTIN + total)."""
        result = _base_result(invoice_number="")
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid  # GSTIN + total = 2 of 3


# ===========================================================================
# SOFT SIGNAL TESTS
# ===========================================================================

class TestSoftSignals:
    """Soft signals: individual failures are tolerated, 2+ cause rejection."""

    def test_single_soft_failure_accepted(self):
        """No invoice keyword but everything else valid → accepted."""
        text = "Some random text with GSTIN 29AABCU9603R1ZM and amounts"
        result = _base_result()
        is_valid, _ = validate_invoice(result, text)
        # Only 1 soft failure (no invoice keyword), should pass
        assert is_valid

    def test_missing_date_only_accepted(self):
        """Missing date is single soft failure → accepted."""
        result = _base_result(invoice_date="")
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid

    def test_high_page_count_only_accepted(self):
        """11 pages is single soft failure → accepted."""
        result = _base_result()
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT, page_count=11)
        assert is_valid

    def test_two_soft_failures_rejected(self):
        """No invoice keyword + missing date → rejected."""
        text = "Some text with GSTIN and amounts but no relevant keyword"
        result = _base_result(invoice_date="")
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "soft signal" in reason

    def test_three_soft_failures_rejected(self):
        """No keyword + no date + high pages → rejected."""
        text = "Random document text"
        result = _base_result(invoice_date="")
        is_valid, reason = validate_invoice(result, text, page_count=15)
        assert not is_valid
        assert "soft signal" in reason

    def test_checksum_fail_plus_no_keyword_rejected(self):
        """Bad checksum + no invoice keyword → 2 soft failures → rejected."""
        # Use structurally valid GSTIN with wrong checksum (change last char)
        text = "Some document with amounts but no relevant keyword"
        result = _base_result(gstin="29AABCU9603R1ZX")  # bad checksum
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "soft signal" in reason


# ===========================================================================
# ACCEPTANCE TESTS (valid invoices)
# ===========================================================================

class TestAcceptance:
    """Valid invoices must be accepted."""

    def test_valid_standard_invoice(self):
        result = _base_result()
        is_valid, reason = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid
        assert reason == ""

    def test_igst_only_invoice(self):
        result = _base_result(cgst=0.0, sgst=0.0, igst=1800.0)
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid

    def test_zero_tax_invoice(self):
        """Tax-exempt invoice with zero taxes → accepted."""
        result = _base_result(cgst=0.0, sgst=0.0, igst=0.0)
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid

    def test_gstin_checksum_fail_but_valid(self):
        """Structural GSTIN valid, checksum fails — single soft signal, still accepted."""
        result = _base_result(gstin="29AABCU9603R1ZX")  # bad checksum
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid  # only 1 soft failure

    def test_total_not_a_year(self):
        """Amount like 2100.00 is NOT a year → accepted."""
        result = _base_result(total_amount=2100.0)
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid

    def test_total_with_decimals_not_year(self):
        """2026.50 is not an exact year integer → accepted."""
        result = _base_result(total_amount=2026.50)
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid

    def test_receipt_keyword_accepted(self):
        """RECEIPT is a valid invoice keyword."""
        text = "RECEIPT\nGSTIN: 29AABCU9603R1ZJ\nTotal: 5000"
        result = _base_result()
        is_valid, _ = validate_invoice(result, text)
        assert is_valid

    def test_bill_keyword_accepted(self):
        """BILL is a valid invoice keyword."""
        text = "BILL OF SUPPLY\nGSTIN: 29AABCU9603R1ZJ\nTotal: 5000"
        result = _base_result()
        is_valid, _ = validate_invoice(result, text)
        assert is_valid


# ===========================================================================
# EDGE CASES
# ===========================================================================

class TestEdgeCases:
    """Boundary conditions and edge cases."""

    def test_rejection_keyword_case_insensitive(self):
        text = _VALID_INVOICE_TEXT + "\ncredit note details"
        result = _base_result()
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "CREDIT NOTE" in reason

    def test_tax_equals_total_accepted(self):
        """Tax == total is unusual but not rejected (e.g., service tax invoice)."""
        result = _base_result(total_amount=1000.0, cgst=500.0, sgst=500.0)
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid

    def test_page_count_10_accepted(self):
        """Exactly 10 pages is within limit."""
        result = _base_result()
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT, page_count=10)
        assert is_valid

    def test_page_count_default_accepted(self):
        """Default page_count=1 is fine."""
        result = _base_result()
        is_valid, _ = validate_invoice(result, _VALID_INVOICE_TEXT)
        assert is_valid

    def test_statement_of_account_rejected(self):
        text = "STATEMENT OF ACCOUNT\nPeriod: Jan 2026\nBalance: 50000"
        result = _base_result()
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "STATEMENT OF ACCOUNT" in reason

    def test_delivery_challan_rejected(self):
        text = _VALID_INVOICE_TEXT.replace("TAX INVOICE", "DELIVERY CHALLAN")
        result = _base_result()
        is_valid, reason = validate_invoice(result, text)
        assert not is_valid
        assert "DELIVERY CHALLAN" in reason
